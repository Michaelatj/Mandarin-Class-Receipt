"""
routes/slides.py - slide decks.

The teacher pastes the JSON a chatbot made from her lesson and can
  - present it on screen share (/slides/<id>/present, only she controls it), and
  - share it with students (/slides/<id>/view). A student opens it on her own phone or laptop. What she sees depends on
    three switches of the teacher: pinyin, Indonesian meanings and answers. The data is filtered on the SERVER
    (services/slides_logic.for_student), so a switched-off answer is never sent to the student's browser.
"""
import logging
from functools import wraps

from flask import (Blueprint, render_template, redirect, url_for, request,
                   session, jsonify, abort)

from .. import db
from ..models import User, SlideDeck, SlideShare, SlideShareStudent, SlideImage
from ..services import slides_images as pics
from ..services import slides_logic as sl
from ..services import slides_share as share
from ..services.pinyin_hints import add_hints

logger = logging.getLogger(__name__)
slides_bp = Blueprint("slides", __name__)

MAX_PAYLOAD_BYTES = 400_000


@slides_bp.context_processor
def _shell_user():
    uid = session.get("user_id")
    return {"shell_user": db.session.get(User, uid) if uid else None}


def guard(api=False, teacher=False):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            uid = session.get("user_id")
            user = db.session.get(User, uid) if uid else None
            if not user:
                return (jsonify(ok=False, msg="Please log in again."), 401) if api else redirect(url_for("auth.login"))
            if teacher and user.role != "teacher":
                return (jsonify(ok=False, msg="You are not allowed to do that."), 403) if api else redirect(url_for("slides.index"))
            return fn(user, *args, **kwargs)
        return wrapper
    return decorator


def _own_deck(user, deck_id):
    deck = db.session.get(SlideDeck, deck_id)
    return deck if deck and deck.teacher_id == user.id else None


def _students():
    return User.query.filter(User.role == "student", User.managed_by.is_(None)).order_by(User.id).all()


@slides_bp.route("/slides")
@guard()
def index(user):
    if user.role != "teacher":                                     # a student sees the decks shared with her
        return render_template("slides/index.html", home=url_for("student.dashboard"), active_nav="slides",
                               teacher=False, decks=share.shared_decks(user), summary=sl.summary)
    decks = SlideDeck.query.filter_by(teacher_id=user.id).order_by(SlideDeck.created_at.desc()).all()
    shares = {s.deck_id: s for s in SlideShare.query.filter(SlideShare.deck_id.in_([d.id for d in decks] or [-1])).all()}
    picked = {}
    for r in SlideShareStudent.query.filter(SlideShareStudent.deck_id.in_(list(shares) or [-1])).all():
        picked.setdefault(r.deck_id, set()).add(r.student_id)
    return render_template("slides/index.html", home=url_for("teacher.dashboard"), active_nav="slides", teacher=True,
                           decks=decks, summary=sl.summary, shares=shares, picked=picked, students=_students())


@slides_bp.route("/slides/new")
@guard(teacher=True)
def new(user):
    return render_template("slides/new.html", home=url_for("slides.index"), active_nav="slides")


@slides_bp.route("/slides/api/create", methods=["POST"])
@guard(api=True, teacher=True)
def api_create(user):
    if (request.content_length or 0) > MAX_PAYLOAD_BYTES:
        return jsonify(ok=False, msg="That deck is too large."), 413
    data = request.get_json(silent=True) or {}
    deck, errors = sl.clean_deck(data.get("deck"))
    if errors:
        return jsonify(ok=False, msg="These slides have problems.", details=errors[:12]), 400
    row = SlideDeck(teacher_id=user.id, title=deck["title"], description=deck["description"], slides=deck["slides"])
    db.session.add(row)
    db.session.commit()
    logger.info("Slide deck %s created by teacher %s (%d slides)", row.id, user.id, len(row.slides))
    return jsonify(ok=True, id=row.id, url=url_for("slides.present", deck_id=row.id)), 201


@slides_bp.route("/slides/<int:deck_id>/present")
@guard(teacher=True)
def present(user, deck_id):
    deck = _own_deck(user, deck_id)
    if not deck:
        abort(404)
    resp = render_template("slides/present.html", deck=deck, slides=pics.with_urls(deck.id, add_hints(deck.slides), False), student=False,
                           cfg={"student": False, "pinyin": True, "mean": True}, back=url_for("slides.index"))
    return resp, 200, {"Cache-Control": "no-store"}


@slides_bp.route("/slides/<int:deck_id>/view")
@guard()
def view(user, deck_id):
    """What a student sees. The teacher can open it too, to check exactly what her students get."""
    deck = db.session.get(SlideDeck, deck_id)
    if not deck or not share.can_view(user, deck):
        abort(404)
    sh = share.settings(deck.id)
    pinyin = True if sh is None else bool(sh.show_pinyin)
    meaning = True if sh is None else bool(sh.show_meaning)
    answers = False if sh is None else bool(sh.show_answers)
    slides = sl.for_student(deck.slides, pinyin=pinyin, meaning=meaning, answers=answers, seed=deck.id)
    slides = pics.with_urls(deck.id, slides, True)
    resp = render_template("slides/present.html", deck=deck, slides=slides, student=True,
                           cfg={"student": True, "pinyin": pinyin, "mean": meaning}, back=url_for("slides.index"))
    return resp, 200, {"Cache-Control": "no-store"}


@slides_bp.route("/slides/api/<int:deck_id>/share", methods=["POST"])
@guard(api=True, teacher=True)
def api_share(user, deck_id):
    """Who gets the deck, and what they may see. New students are notified; students who already had it are told
    when the answers are opened."""
    deck = _own_deck(user, deck_id)
    if not deck:
        return jsonify(ok=False, msg="Deck not found."), 404
    data = request.get_json(silent=True) or {}
    from ..services.notify import notify

    before = share.student_ids_with_access(deck.id)
    row = share.settings(deck.id)
    answers_were_open = bool(row and row.show_answers)
    if not row:
        row = SlideShare(deck_id=deck.id, assign_all=False, show_pinyin=True, show_meaning=True, show_answers=False)
        db.session.add(row)
    for key, col in (("show_pinyin", "show_pinyin"), ("show_meaning", "show_meaning"), ("show_answers", "show_answers")):
        if key in data:
            setattr(row, col, bool(data[key]))
    if "assign_all" in data:
        row.assign_all = bool(data["assign_all"])
    if "student_ids" in data:
        raw = data["student_ids"] if isinstance(data["student_ids"], list) else []
        wanted = {int(x) for x in raw if str(x).isdigit()}
        valid = {u.id for u in User.query.filter(User.id.in_(wanted or [-1]), User.role == "student",
                                                 User.managed_by.is_(None)).all()}
        existing = {r.student_id: r for r in SlideShareStudent.query.filter_by(deck_id=deck.id).all()}
        for sid, r in existing.items():
            if sid not in valid:
                db.session.delete(r)
        for sid in valid - set(existing):
            db.session.add(SlideShareStudent(deck_id=deck.id, student_id=sid))
    db.session.flush()

    after = share.student_ids_with_access(deck.id)
    fresh = after - before
    open_now = (not answers_were_open) and bool(row.show_answers)
    told = 0
    url = url_for("slides.view", deck_id=deck.id)
    if fresh:
        notify(fresh, "slides", "New slides: " + deck.title, "Open them anytime and practice at your own pace.", url)
        told += len(fresh)
    if open_now and (after - fresh):
        notify(after - fresh, "slides", "Answers are open: " + deck.title, "You can now see the answers in these slides.", url)
        told += len(after - fresh)
    from datetime import datetime
    row.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(ok=True, told=told, shared=len(after))


@slides_bp.route("/slides/api/<int:deck_id>/delete", methods=["POST"])
@guard(api=True, teacher=True)
def api_delete(user, deck_id):
    deck = _own_deck(user, deck_id)
    if not deck:
        return jsonify(ok=False, msg="Deck not found."), 404
    SlideShareStudent.query.filter_by(deck_id=deck.id).delete(synchronize_session=False)
    SlideShare.query.filter_by(deck_id=deck.id).delete(synchronize_session=False)
    SlideImage.query.filter_by(deck_id=deck.id).delete(synchronize_session=False)
    db.session.delete(deck)
    db.session.commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------------------------------------------
@slides_bp.route("/slides/<int:deck_id>/images")
@guard(teacher=True)
def images(user, deck_id):
    deck = _own_deck(user, deck_id)
    if not deck:
        abort(404)
    have = pics.by_name(deck.id)
    rows = []
    for i, s in enumerate(deck.slides):
        if s.get("type") not in sl.IMAGE_TYPES:
            continue
        pic = s.get("image") or {}
        row = have.get(pic.get("name"))
        label = s.get("question") or s.get("title") or s.get("formula") or ""
        rows.append({"index": i, "number": i + 1, "type": s["type"], "label": label, "name": pic.get("name", ""),
                     "desc": pic.get("desc", ""), "position": pic.get("position", "kanan"),
                     "url": pics.url_of(row) if row else ""})
    resp = render_template("slides/images.html", deck=deck, rows=rows, positions=sl.IMAGE_POSITIONS,
                           home=url_for("slides.index"), active_nav="slides")
    return resp, 200, {"Cache-Control": "no-store"}


@slides_bp.route("/slides/api/<int:deck_id>/images", methods=["POST"])
@guard(api=True, teacher=True)
def api_image_upload(user, deck_id):
    """One picture. With "index" it goes to that slide; without, it goes to every slide that asks for its name."""
    bad = lambda msg, code=400: (jsonify(ok=False, msg=msg), code)
    deck = _own_deck(user, deck_id)
    if not deck:
        return bad("Deck not found.", 404)
    if (request.content_length or 0) > pics.MAX_IMAGE_BYTES + 20_000:
        return bad("Gambar terlalu besar.", 413)
    upload = request.files.get("file")
    data = upload.read() if upload else b""
    mime = pics.sniff(data)
    if not mime or len(data) > pics.MAX_IMAGE_BYTES:
        return bad("File harus gambar JPG, PNG, atau WEBP.")

    slides = [dict(s) for s in deck.slides]
    index = request.form.get("index", "")
    file_name = sl.image_name(upload.filename)
    if index:
        if not index.isdigit() or int(index) >= len(slides) or slides[int(index)].get("type") not in sl.IMAGE_TYPES:
            return bad("Slide ini tidak bisa diberi gambar.")
        s = slides[int(index)]
        name = (s.get("image") or {}).get("name") or file_name or f"slide-gambar-{int(index) + 1}"
        if not s.get("image"):
            s["image"] = {"name": name, "position": "kanan", "desc": ""}
    else:
        name = file_name
        if name not in {s["image"]["name"] for s in slides if s.get("image")}:
            return bad(f'Tidak ada slide yang meminta gambar bernama "{name or upload.filename}".', 404)
    have = pics.by_name(deck.id)
    if name not in have and len(have) >= pics.MAX_IMAGES_PER_DECK:
        return bad("Gambar di deck ini sudah terlalu banyak.", 429)
    pics.save(deck.id, name, data, mime)
    deck.slides = slides
    db.session.commit()
    return jsonify(ok=True, name=name)


@slides_bp.route("/slides/api/<int:deck_id>/slide-image", methods=["POST"])
@guard(api=True, teacher=True)
def api_slide_image(user, deck_id):
    """Move the picture of a slide ("position") or take it off the slide ("remove")."""
    deck = _own_deck(user, deck_id)
    data = request.get_json(silent=True) or {}
    index = data.get("index")
    if not deck or not isinstance(index, int) or not 0 <= index < len(deck.slides) or not deck.slides[index].get("image"):
        return jsonify(ok=False, msg="Slide tidak ditemukan."), 404
    slides = [dict(s) for s in deck.slides]
    if data.get("remove"):
        del slides[index]["image"]
        pics.drop_unused(deck.id, slides)
    elif data.get("position") in sl.IMAGE_POSITIONS:
        slides[index]["image"] = dict(slides[index]["image"], position=data["position"])
    else:
        return jsonify(ok=False, msg="Posisi tidak dikenal."), 400
    deck.slides = slides
    db.session.commit()
    return jsonify(ok=True)


@slides_bp.route("/slides/<int:deck_id>/image/<int:image_id>")
@guard()
def image(user, deck_id, image_id):
    deck = db.session.get(SlideDeck, deck_id)
    row = db.session.get(SlideImage, image_id)
    if not deck or not row or row.deck_id != deck.id or not share.can_view(user, deck):
        abort(404)
    return row.data, 200, {"Content-Type": row.mime, "Cache-Control": "private, max-age=86400",
                           "X-Content-Type-Options": "nosniff"}
