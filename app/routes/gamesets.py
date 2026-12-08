"""
routes/gamesets.py - game sets: the teacher's own word lists, played with the Bonus Courses games.

The teacher pastes the JSON a chatbot made from her lesson, gives the set to all students or chosen ones
(they get a notification), and a student who plays the games earns points. Points lift the badge (see
services/gamepoints.py). Only assigned students earn points; the teacher can open a set to try it.
"""
import logging
from datetime import datetime
from functools import wraps

from flask import (Blueprint, render_template, redirect, url_for, request, session, jsonify, abort)
from sqlalchemy import func

from .. import db
from ..models import User, GameSet, GameSetAssign, GameSetPlay, GameSetGames
from ..services import gamesets_logic as gl
from ..services.gamepoints import POINTS_PER_STEP, steps, total_points

logger = logging.getLogger(__name__)
gamesets_bp = Blueprint("gamesets", __name__)

# Story time needs hand-written stories, so it is not part of a set. Order = the order on screen.
GAME_LABELS = [("race", "🏎️ Racing"), ("speed", "⚡ Speed round"), ("ladder", "🪜 Level ladder"), ("memory", "🃏 Memory match"),
               ("match", "🔗 Draw the lines"), ("fill", "✏️ Fill the blank"), ("riddle", "🧩 Riddles")]
GAMES = tuple(g for g, _ in GAME_LABELS)
GAME_NAMES = {g: label.split(" ", 1)[1] for g, label in GAME_LABELS}
MAX_REWARD = 50
MAX_PAYLOAD_BYTES = 300_000


@gamesets_bp.context_processor
def _shell_user():
    uid = session.get("user_id")
    return {"shell_user": db.session.get(User, uid) if uid else None, "active_nav": "hsk"}


def guard(api=False, teacher=False):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            uid = session.get("user_id")
            user = db.session.get(User, uid) if uid else None
            if not user:
                return (jsonify(ok=False, msg="Please log in again."), 401) if api else redirect(url_for("auth.login"))
            if teacher and user.role != "teacher":
                return (jsonify(ok=False, msg="You are not allowed to do that."), 403) if api else redirect(url_for("student.dashboard"))
            return fn(user, *args, **kwargs)
        return wrapper
    return decorator


def _can_open(user, gs):
    """The owner (to preview), or a student the set was given to."""
    if user.role == "teacher":
        return gs.teacher_id == user.id
    return bool(gs.assign_all) or GameSetAssign.query.filter_by(set_id=gs.id, student_id=user.id).first() is not None


def _get(user, set_id, api=False):
    gs = db.session.get(GameSet, set_id)
    if not gs or not _can_open(user, gs):
        if api:
            return None
        abort(404)
    return gs


def _students():
    return User.query.filter(User.role == "student", User.managed_by.is_(None)).order_by(User.id).all()


def _badge_key(user):
    if user.role != "student":
        return "gold"
    from .schedule import streak_view
    return (streak_view(user.id) or {}).get("key", "gold")


# ---------------------------------------------------------------- which games a set offers
def _allowed(set_id):
    """The games students may play in this set, in screen order. All of them unless the teacher chose some."""
    row = db.session.get(GameSetGames, set_id)
    chosen = row.games if row and isinstance(row.games, list) else []
    picked = [g for g in GAMES if g in chosen]
    return picked or list(GAMES)


def _allowed_map(set_ids):
    rows = {r.set_id: r.games for r in GameSetGames.query.filter(GameSetGames.set_id.in_(list(set_ids) or [-1])).all()}
    out = {}
    for sid in set_ids:
        picked = [g for g in GAMES if g in (rows.get(sid) or [])]
        out[sid] = picked or list(GAMES)
    return out


def _set_allowed(set_id, chosen):
    row = db.session.get(GameSetGames, set_id)
    if len(chosen) == len(GAMES):                    # everything open = the default, no row needed
        if row:
            db.session.delete(row)
    elif row:
        row.games = chosen
    else:
        db.session.add(GameSetGames(set_id=set_id, games=chosen))


def _names(games):
    return ", ".join(GAME_NAMES[g] for g in games)


# ---------------------------------------------------------------- pages
# The teacher makes and gives out sets inside the Games page of Bonus Courses (see panel_data); a student
# plays one on its own page, which is also where the notification leads.
@gamesets_bp.route("/gamesets")
@guard()
def index(user):
    return redirect(url_for("hsk.lobby"))


def panel_data(user):
    """What the Games page needs to show the \"own material\" panel (teacher) or \"from your teacher\" (student)."""
    if user.role == "teacher":
        sets = GameSet.query.filter_by(teacher_id=user.id).order_by(GameSet.created_at.desc()).all()
        ids = [g.id for g in sets]
        assigned, plays = {}, {}
        if ids:
            for sid_set, stu in db.session.query(GameSetAssign.set_id, GameSetAssign.student_id).filter(GameSetAssign.set_id.in_(ids)):
                assigned.setdefault(sid_set, set()).add(stu)
            for set_id, stu, games, pts in (db.session.query(GameSetPlay.set_id, GameSetPlay.student_id,
                                                              func.count(GameSetPlay.id), func.sum(GameSetPlay.points_awarded))
                                            .filter(GameSetPlay.set_id.in_(ids), GameSetPlay.plays > 0)
                                            .group_by(GameSetPlay.set_id, GameSetPlay.student_id)):
                plays.setdefault(set_id, {})[stu] = (games, int(pts or 0))
        return {"gs_teacher": True, "gs_sets": sets, "gs_students": _students(), "gs_assigned": assigned,
                "gs_plays": plays, "gs_per_step": POINTS_PER_STEP, "gs_max_reward": MAX_REWARD,
                "gs_games": _allowed_map(ids), "gs_game_labels": GAME_LABELS, "gs_game_names": GAME_NAMES}
    mine = [a.set_id for a in GameSetAssign.query.filter_by(student_id=user.id).all()]
    sets = (GameSet.query.filter(db.or_(GameSet.assign_all.is_(True), GameSet.id.in_(mine or [-1])))
            .order_by(GameSet.created_at.desc()).all())
    pts = dict(db.session.query(GameSetPlay.set_id, func.sum(GameSetPlay.points_awarded))
               .filter(GameSetPlay.student_id == user.id).group_by(GameSetPlay.set_id).all())
    total = total_points([user.id]).get(user.id, 0)
    return {"gs_teacher": False, "gs_sets": sets, "gs_pts": pts, "gs_total": total, "gs_per_step": POINTS_PER_STEP,
            "gs_to_next": POINTS_PER_STEP - total % POINTS_PER_STEP,
            "gs_games": _allowed_map([g.id for g in sets]), "gs_game_labels": GAME_LABELS, "gs_game_names": GAME_NAMES}


@gamesets_bp.route("/gamesets/<int:set_id>/play")
@guard()
def play(user, set_id):
    gs = _get(user, set_id)
    best = {r.game: {"best": r.best or 0, "plays": r.plays or 0}
            for r in GameSetPlay.query.filter_by(set_id=gs.id, student_id=user.id).all()}
    total = total_points([user.id]).get(user.id, 0) if user.role == "student" else 0
    allowed = _allowed(gs.id)
    resp = render_template("gamesets/play.html", home=url_for("hsk.lobby"), gs=gs, best=best,
                           allowed=allowed, game_labels=GAME_LABELS,
                           autostart=allowed[0] if len(allowed) == 1 else "",   # one game chosen: go straight into it
                           badge_key=_badge_key(user), scores=user.role == "student" and gs.reward > 0,
                           preview=user.role == "teacher", total=total, per_step=POINTS_PER_STEP)
    return resp, 200, {"Cache-Control": "no-store"}


# ---------------------------------------------------------------- data for the games
@gamesets_bp.route("/gamesets/<int:set_id>/data.json")
@guard(api=True)
def data(user, set_id):
    gs = _get(user, set_id, api=True)
    if not gs:
        return jsonify(ok=False, msg="Not found."), 404
    return jsonify(gs.words), 200, {"Cache-Control": "no-store"}


@gamesets_bp.route("/gamesets/<int:set_id>/leaderboard/<game>")
@guard(api=True)
def leaderboard(user, set_id, game):
    """Best scores of one game of a set, students only. game "all" adds up the best score of every game."""
    gs = _get(user, set_id, api=True)
    if not gs or (game != "all" and game not in GAMES):
        return jsonify(ok=False, msg="bad request"), 400
    limit = 50 if user.role == "teacher" else 10
    if game == "all":
        total = func.sum(GameSetPlay.best)
        sums = (db.session.query(GameSetPlay.student_id, total, func.sum(GameSetPlay.plays))
                .filter(GameSetPlay.set_id == gs.id).group_by(GameSetPlay.student_id)
                .having(total > 0).order_by(total.desc()).limit(limit * 2).all())
        users = {u.id: u for u in User.query.filter(User.id.in_([s[0] for s in sums] or [-1]), User.role == "student").all()}
        rows = [(int(b), int(p or 0), users[sid]) for sid, b, p in sums if sid in users][:limit]
    else:
        rows = (db.session.query(GameSetPlay.best, GameSetPlay.plays, User)
                .join(User, User.id == GameSetPlay.student_id)
                .filter(GameSetPlay.set_id == gs.id, GameSetPlay.game == game, GameSetPlay.best > 0, User.role == "student")
                .order_by(GameSetPlay.best.desc(), GameSetPlay.last_at.asc()).limit(limit).all())
    return jsonify(ok=True, rows=[{"name": u.name(), "best": b, "plays": p, "me": u.id == user.id} for b, p, u in rows])


@gamesets_bp.route("/gamesets/<int:set_id>/score", methods=["POST"])
@guard(api=True)
def score(user, set_id):
    """Save a finished game. The best score is kept; points are paid once per game for finishing it and once
    more for a great result, and only to a student the set was given to."""
    gs = _get(user, set_id, api=True)
    if not gs:
        return jsonify(ok=False, msg="Not found."), 404
    body = request.get_json(silent=True) or {}
    game, sc, great = body.get("game"), body.get("score"), body.get("great") is True
    if game not in GAMES or not isinstance(sc, int) or isinstance(sc, bool) or not 0 <= sc <= 5000:
        return jsonify(ok=False, msg="bad request"), 400
    if game not in _allowed(gs.id):
        return jsonify(ok=False, msg="This game is not part of this set."), 400
    if user.role != "student":
        return jsonify(ok=True, preview=True, best=sc, record=False, plays=1)     # the teacher is only trying it

    row = GameSetPlay.query.filter_by(set_id=gs.id, student_id=user.id, game=game).first()
    if not row:
        row = GameSetPlay(set_id=gs.id, student_id=user.id, game=game, best=0, plays=0, points_awarded=0)
        db.session.add(row)
    record = sc > (row.best or 0)
    if record:
        row.best = sc
    row.plays = (row.plays or 0) + 1
    row.last_at = datetime.utcnow()

    gained = 0
    reward = max(0, min(MAX_REWARD, gs.reward or 0))
    if reward and sc > 0 and not row.got_play:
        row.got_play, gained = True, gained + reward
    if reward and sc > 0 and great and not row.got_great:
        row.got_great, gained = True, gained + reward
    row.points_awarded = (row.points_awarded or 0) + gained
    try:
        db.session.commit()
    except Exception:                      # two taps at once can race on the unique key
        db.session.rollback()
        logger.exception("game set score failed")
        return jsonify(ok=False, msg="could not save"), 500

    out = {"ok": True, "best": row.best, "record": record, "plays": row.plays, "gained": gained}
    out.update(_rank(gs.id, game, row.best))
    if gained:
        out.update(_after_points(user, gained))
    return jsonify(out)


def _rank(set_id, game, best):
    """Where a best score stands among the students who played this game of this set."""
    try:
        base = (db.session.query(func.count(GameSetPlay.id)).join(User, User.id == GameSetPlay.student_id)
                .filter(GameSetPlay.set_id == set_id, GameSetPlay.game == game, User.role == "student"))
        players = base.filter(GameSetPlay.best > 0).scalar() or 0
        better = base.filter(GameSetPlay.best > (best or 0)).scalar() or 0
        return {"rank": better + 1, "players": max(players, better + 1)} if best else {}
    except Exception:
        db.session.rollback()
        return {}


def _after_points(user, gained):
    """The sentence for the end screen, and whether the badge just went up."""
    try:
        from ..services.streaks import attendance_streak, tier_for
        r = attendance_streak(user.id)
        if not r:
            return {"msg": f"+{gained} points"}
        total = r["points"]
        before = tier_for(r["current"] + steps(total - gained))["index"]
        up = r["tier"]["index"] > before
        msg = f"+{gained} points for your badge (total {total})"
        if up:
            msg += f" · New badge: {r['tier']['name']}!"
        return {"msg": msg, "tier_up": up, "badge_key": r["tier"]["key"]}
    except Exception:
        db.session.rollback()
        return {"msg": f"+{gained} points"}


# ---------------------------------------------------------------- teacher API
@gamesets_bp.route("/gamesets/api/create", methods=["POST"])
@guard(api=True, teacher=True)
def api_create(user):
    if (request.content_length or 0) > MAX_PAYLOAD_BYTES:
        return jsonify(ok=False, msg="That set is too large."), 413
    data = request.get_json(silent=True) or {}
    clean, errors = gl.clean_set(data.get("set"))
    if errors:
        return jsonify(ok=False, msg="This word list has problems.", details=errors[:12]), 400
    gs = GameSet(teacher_id=user.id, title=clean["title"], description=clean["description"], words=clean["words"])
    db.session.add(gs)
    db.session.commit()
    return jsonify(ok=True, id=gs.id), 201


@gamesets_bp.route("/gamesets/api/<int:set_id>/update", methods=["POST"])
@guard(api=True, teacher=True)
def api_update(user, set_id):
    gs = _get(user, set_id, api=True)
    if not gs:
        return jsonify(ok=False, msg="Set not found."), 404
    data = request.get_json(silent=True) or {}
    if "title" in data:
        title = str(data["title"]).strip()[:200]
        if not title:
            return jsonify(ok=False, msg="The title cannot be empty."), 400
        gs.title = title
    if "reward" in data:
        try:
            gs.reward = max(0, min(MAX_REWARD, int(data["reward"])))
        except (TypeError, ValueError):
            return jsonify(ok=False, msg="Points must be a whole number."), 400

    from ..services.notify import notify, student_ids
    url = url_for("gamesets.play", set_id=gs.id)

    before = _allowed(gs.id)
    if "games" in data:
        raw = data["games"] if isinstance(data["games"], list) else []
        chosen = [g for g in GAMES if g in raw]
        if not chosen:
            return jsonify(ok=False, msg="Pick at least one game."), 400
        _set_allowed(gs.id, chosen)
    games = [g for g in GAMES if g in data["games"]] if "games" in data else before
    changed = "games" in data and games != before
    restricted = games != list(GAMES)

    fresh, was_all = set(), bool(gs.assign_all)
    if "assign_all" in data:
        gs.assign_all = bool(data["assign_all"])
        if gs.assign_all and not was_all:
            fresh |= set(student_ids())
    if "student_ids" in data:
        raw = data["student_ids"] if isinstance(data["student_ids"], list) else []
        wanted = {int(x) for x in raw if str(x).isdigit()}
        valid = {u.id for u in User.query.filter(User.id.in_(wanted or [-1]), User.role == "student",
                                                 User.managed_by.is_(None)).all()}
        existing = {a.student_id: a for a in GameSetAssign.query.filter_by(set_id=gs.id).all()}
        for sid, row in existing.items():
            if sid not in valid:
                db.session.delete(row)
        new = valid - set(existing)
        for sid in new:
            db.session.add(GameSetAssign(set_id=gs.id, student_id=sid))
        if not gs.assign_all:
            fresh |= new
    db.session.flush()

    # who gets a notification: new students hear about the set; students who already had it hear if the games changed
    again = set()
    if changed:
        everyone = set(student_ids()) if gs.assign_all else {a.student_id for a in GameSetAssign.query.filter_by(set_id=gs.id).all()}
        again = everyone - fresh
    if fresh:
        notify(fresh, "game", "New game: " + gs.title,
               "Play it to earn points for your badge." + (f" Games: {_names(games)}." if restricted else ""), url)
    if again:
        notify(again, "game", "Game updated: " + gs.title,
               f"Now play: {_names(games)}." if restricted else "All games are open again.", url)
    db.session.commit()
    return jsonify(ok=True, told=len(fresh) + len(again))


@gamesets_bp.route("/gamesets/api/<int:set_id>/delete", methods=["POST"])
@guard(api=True, teacher=True)
def api_delete(user, set_id):
    gs = _get(user, set_id, api=True)
    if not gs:
        return jsonify(ok=False, msg="Set not found."), 404
    # the points already earned stay with the students, so the delete removes only the set and the assignments
    GameSetAssign.query.filter_by(set_id=gs.id).delete(synchronize_session=False)
    db.session.delete(gs)
    db.session.commit()
    return jsonify(ok=True)
