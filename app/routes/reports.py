"""
routes/reports.py - "there is a mistake here" reports on study material.

Anyone logged in can report a word, a speaking line, a story scene or a slide. The teacher reads them on /reports
and exports the open ones as Markdown, grouped by HSK level, to fix the material (or hand it to an AI).
"""
import json
from datetime import datetime, timedelta

from flask import (Blueprint, Response, abort, jsonify, redirect, render_template, request, session, url_for)

from .. import db
from ..models import ContentReport, SlideDeck, User
from ..services import slides_share as share
from .hsk import LEVELS, _allowed_levels, _entries, _riddles

reports_bp = Blueprint("reports", __name__)

# keep the keys in step with static/js/report.js
CATEGORIES = {
    "hanzi": "Hanzi salah", "pinyin": "Pinyin salah", "arti": "Arti kurang tepat",
    "penjelasan": "Penjelasan kurang / kurang detail", "contoh": "Contoh kalimat bermasalah",
    "soal": "Soal / jawaban salah", "audio": "Suara salah", "lain": "Lainnya",
}
SOURCES = {"word": "Kosakata", "speaking": "Speaking Taiwan", "story": "Story time", "slide": "Slide"}
MAX_OPEN_PER_USER = 500


def _user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


@reports_bp.context_processor
def _shell_user():
    return {"shell_user": _user(), "active_nav": "hsk"}


def _clean_context(raw):
    """Small flat dictionary of strings sent by the page (speaking and story text)."""
    if not isinstance(raw, dict):
        return {}
    return {str(k)[:30]: str(v)[:600] for k, v in list(raw.items())[:12] if isinstance(v, (str, int)) and str(v).strip()}


@reports_bp.route("/reports", methods=["POST"])
def create():
    user = _user()
    if not user:
        return jsonify(ok=False, msg="Silakan login lagi."), 401
    body = request.get_json(silent=True)
    body = body if isinstance(body, dict) else {}
    bad = lambda msg="Laporan tidak valid.", code=400: (jsonify(ok=False, msg=msg), code)

    source, ref = body.get("source"), str(body.get("ref", ""))[:80]
    level = body.get("level")
    level = int(level) if str(level).isdigit() else 0
    raw_cats = body.get("categories") if isinstance(body.get("categories"), list) else []
    cats = [c for c in CATEGORIES if c in raw_cats]
    note = str(body.get("note") or "").strip()[:1000]
    if source not in SOURCES or not ref:
        return bad()
    if not cats and not note:
        return bad("Centang minimal satu masalah atau tulis catatan.")
    if level and level not in LEVELS:
        level = 0

    owner_id, title, snapshot = None, str(body.get("title") or "")[:200], None
    if source == "slide":
        deck_id, _, index = ref.partition(":")
        deck = db.session.get(SlideDeck, int(deck_id)) if deck_id.isdigit() else None
        if not deck or not share.can_view(user, deck) or not index.isdigit() or int(index) >= len(deck.slides):
            return bad("Slide tidak ditemukan.", 404)
        slide = deck.slides[int(index)]
        owner_id, snapshot = deck.teacher_id, {"deck": deck.title, "slide_number": int(index) + 1, "slide": slide}
        title = f"{deck.title} - slide {int(index) + 1}"[:200]
    else:
        if level not in _allowed_levels(user):
            return bad("Level ini belum dibuka.", 403)
        if source == "word":
            entry = next((e for e in _entries(level) if str(e["n"]) == ref), None)
            if not entry:
                return bad("Kata tidak ditemukan.", 404)
            title, snapshot = entry["hanzi"], dict(entry)
            riddle = _riddles(level).get(entry["hanzi"])
            if riddle:
                snapshot["riddle"] = riddle
        else:
            snapshot = _clean_context(body.get("context"))

    row = ContentReport.query.filter_by(user_id=user.id, source=source, level=level, ref=ref, status="open").first()
    if not row:
        if ContentReport.query.filter_by(user_id=user.id, status="open").count() >= MAX_OPEN_PER_USER:
            return bad("Laporan terbuka sudah terlalu banyak.", 429)
        row = ContentReport(user_id=user.id, source=source, level=level, ref=ref)
        db.session.add(row)
    else:                                   # reported again: add to what is already there, lose nothing
        old = [c for c in (row.categories or "").split(",") if c]
        cats = [c for c in CATEGORIES if c in old or c in cats]
        if row.note and note and note not in row.note:
            note = f"{row.note}\n{note}"[:1000]
        note = note or row.note
    row.owner_id, row.title, row.snapshot = owner_id, title, snapshot
    row.categories, row.note, row.updated_at = ",".join(cats), note, datetime.utcnow()
    db.session.commit()
    return jsonify(ok=True)


def _visible(user):
    """Reports this teacher may read: all Bonus Courses reports, and slide reports of her own decks."""
    return ContentReport.query.filter(db.or_(ContentReport.owner_id.is_(None), ContentReport.owner_id == user.id))


def _rows(user, status, level=None):
    q = _visible(user).filter(ContentReport.status == status)
    if level is not None:
        q = q.filter(ContentReport.level == level)
    rows = q.order_by(ContentReport.level, ContentReport.source, ContentReport.ref, ContentReport.id).all()
    return sorted(rows, key=lambda r: (r.level or 99, r.source, int(r.ref) if r.ref.isdigit() else 0, r.ref, r.id))


def _names(rows):
    ids = {r.user_id for r in rows} or {-1}
    return {u.id: u.name() for u in User.query.filter(User.id.in_(ids)).all()}


def _level_name(level):
    return LEVELS[level]["name"] if level in LEVELS else "Tanpa level HSK"


def build_markdown(rows, names, today):
    out = [f"# Laporan koreksi materi ({today})", "",
           f"Total: {len(rows)} laporan.", "",
           "Petunjuk untuk AI yang mengecek:",
           "- Periksa tiap laporan terhadap data di bawahnya, lalu perbaiki di file sumbernya.",
           "- Kosakata ada di `app/data/hsk<level>.json` (cari dengan `n`), teka-teki di `app/data/riddles<level>.json`.",
           "- Speaking ada di `app/data/speaking_tw<level>.json`, cerita di `app/static/js/hsk-stories<level>.js`.",
           "- Slide disimpan di database: berikan JSON slide yang sudah diperbaiki.",
           "- Jangan mengubah bagian yang tidak bermasalah. Kalau laporannya ternyata keliru, jelaskan alasannya.", ""]
    level = object()
    for i, r in enumerate(rows, 1):
        if r.level != level:
            level = r.level
            out += [f"## {_level_name(level)}", ""]
        cats = ", ".join(CATEGORIES.get(c, c) for c in (r.categories or "").split(",") if c) or "-"
        where = f"n={r.ref}" if r.source == "word" else f"ref={r.ref}"
        out += [f"### {i}. [{SOURCES.get(r.source, r.source)}] {' '.join((r.title or '').split())} ({where})", "",
                f"- Masalah: {cats}",
                f"- Dilaporkan oleh: {names.get(r.user_id, '?')}, {(r.updated_at + timedelta(hours=7)):%Y-%m-%d %H:%M} WIB"]
        if r.note:
            out += ["- Catatan:"] + [f"  > {line}" for line in r.note.splitlines()]
        if r.snapshot:
            out += ["", "~~~~json", json.dumps(r.snapshot, ensure_ascii=False, indent=2), "~~~~"]
        out.append("")
    if not rows:
        out.append("Tidak ada laporan terbuka.")
    return "\n".join(out) + "\n"


def _teacher():
    user = _user()
    return user if user and user.role == "teacher" else None


def _level_arg():
    v = request.args.get("level", "")
    return int(v) if v.isdigit() else None


@reports_bp.route("/reports")
def index():
    user = _teacher()
    if not user:
        return redirect(url_for("auth.login" if not _user() else "hsk.lobby"))
    status = "fixed" if request.args.get("status") == "fixed" else "open"
    rows = _rows(user, status)
    groups = {}
    for r in rows:
        groups.setdefault(r.level, []).append(r)
    resp = render_template("reports/index.html", home=url_for("hsk.lobby"), status=status, total=len(rows),
                           groups=[(lv, _level_name(lv), items) for lv, items in groups.items()], names=_names(rows),
                           cats=CATEGORIES, sources=SOURCES)
    return resp, 200, {"Cache-Control": "no-store"}


@reports_bp.route("/reports/export.md")
def export():
    user = _teacher()
    if not user:
        abort(403)
    level = _level_arg()
    rows = _rows(user, "open", level)
    today = (datetime.utcnow() + timedelta(hours=7)).strftime("%Y-%m-%d")
    name = f"koreksi-{'hsk' + str(level) if level else 'lainnya' if level == 0 else 'semua'}-{today}.md"
    return Response(build_markdown(rows, _names(rows), today), mimetype="text/markdown",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


@reports_bp.route("/reports/<int:report_id>/<action>", methods=["POST"])
def change(report_id, action):
    user = _teacher()
    if not user:
        return jsonify(ok=False, msg="Tidak diizinkan."), 403
    row = _visible(user).filter(ContentReport.id == report_id).first()
    if not row or action not in ("fixed", "open", "delete"):
        return jsonify(ok=False, msg="Laporan tidak ditemukan."), 404
    if action == "delete":
        db.session.delete(row)
    else:
        row.status = action
    db.session.commit()
    return jsonify(ok=True)
