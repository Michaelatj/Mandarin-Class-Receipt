"""
routes/slides.py - slide decks the teacher presents on screen share.

The teacher pastes the JSON a chatbot made from her lesson, then opens the presenter and drives it with the
keyboard. Students only watch the shared screen, so there is no student page and nothing to sync.
"""
import logging
from functools import wraps

from flask import (Blueprint, render_template, redirect, url_for, request,
                   session, jsonify, abort)

from .. import db
from ..models import User, SlideDeck
from ..services import slides_logic as sl

logger = logging.getLogger(__name__)
slides_bp = Blueprint("slides", __name__)

MAX_PAYLOAD_BYTES = 400_000


@slides_bp.context_processor
def _shell_user():
    uid = session.get("user_id")
    return {"shell_user": db.session.get(User, uid) if uid else None}


def teacher_only(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        uid = session.get("user_id")
        user = db.session.get(User, uid) if uid else None
        api = request.path.startswith("/slides/api/")
        if not user:
            return (jsonify(ok=False, msg="Please log in again."), 401) if api else redirect(url_for("auth.login"))
        if user.role != "teacher":
            return (jsonify(ok=False, msg="You are not allowed to do that."), 403) if api else redirect(url_for("student.dashboard"))
        return fn(user, *args, **kwargs)
    return wrapper


def _own_deck(user, deck_id):
    deck = db.session.get(SlideDeck, deck_id)
    return deck if deck and deck.teacher_id == user.id else None


@slides_bp.route("/slides")
@teacher_only
def index(user):
    decks = SlideDeck.query.filter_by(teacher_id=user.id).order_by(SlideDeck.created_at.desc()).all()
    return render_template("slides/index.html", home=url_for("teacher.dashboard"), active_nav="slides",
                           decks=decks, summary=sl.summary)


@slides_bp.route("/slides/new")
@teacher_only
def new(user):
    return render_template("slides/new.html", home=url_for("slides.index"), active_nav="slides")


@slides_bp.route("/slides/api/create", methods=["POST"])
@teacher_only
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
@teacher_only
def present(user, deck_id):
    deck = _own_deck(user, deck_id)
    if not deck:
        abort(404)
    resp = render_template("slides/present.html", deck=deck, back=url_for("slides.index"))
    return resp, 200, {"Cache-Control": "no-store"}


@slides_bp.route("/slides/api/<int:deck_id>/delete", methods=["POST"])
@teacher_only
def api_delete(user, deck_id):
    deck = _own_deck(user, deck_id)
    if not deck:
        return jsonify(ok=False, msg="Deck not found."), 404
    db.session.delete(deck)
    db.session.commit()
    return jsonify(ok=True)
