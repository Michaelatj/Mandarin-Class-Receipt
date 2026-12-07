"""
services/gamepoints.py - badge points earned in the teacher's game sets.

Every POINTS_PER_STEP points count as one extra class in a row for the BADGE (not for the attendance
streak itself, which still resets when a class is missed). So a student who plays the assigned games
climbs Bronze > Silver > Gold ... faster, and keeps part of the badge after a missed class.
Change POINTS_PER_STEP to make the badge rise faster (smaller) or slower (bigger).
"""
from sqlalchemy import func

from .. import db
from ..models import GameSetPlay

POINTS_PER_STEP = 50


def total_points(student_ids):
    """{student_id: points}. Never raises (before the table exists everybody simply has 0)."""
    ids = list(student_ids)
    if not ids:
        return {}
    try:
        rows = (db.session.query(GameSetPlay.student_id, func.coalesce(func.sum(GameSetPlay.points_awarded), 0))
                .filter(GameSetPlay.student_id.in_(ids)).group_by(GameSetPlay.student_id).all())
    except Exception:
        db.session.rollback()
        return {}
    return {sid: int(p or 0) for sid, p in rows}


def steps(points):
    return int(points or 0) // POINTS_PER_STEP
