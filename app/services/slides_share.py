"""
services/slides_share.py - who can open a shared slide deck and with which settings.
"""
from .. import db
from ..models import SlideDeck, SlideShare, SlideShareStudent, User


def settings(deck_id):
    """The share row of a deck, or None when it was never shared."""
    return db.session.get(SlideShare, deck_id)


def student_ids_with_access(deck_id):
    """Ids of the students who can open the deck right now."""
    sh = settings(deck_id)
    if not sh:
        return set()
    if sh.assign_all:
        return {u.id for u in User.query.filter_by(role="student").all()}
    return {r.student_id for r in SlideShareStudent.query.filter_by(deck_id=deck_id).all()}


def can_view(user, deck):
    if user.role == "teacher":
        return deck.teacher_id == user.id
    sh = settings(deck.id)
    if not sh:
        return False
    if sh.assign_all:
        return True
    return SlideShareStudent.query.filter_by(deck_id=deck.id, student_id=user.id).first() is not None


def shared_decks(user):
    """Decks shared with a student, newest first."""
    ids = {r.deck_id for r in SlideShareStudent.query.filter_by(student_id=user.id).all()}
    ids |= {s.deck_id for s in SlideShare.query.filter_by(assign_all=True).all()}
    if not ids:
        return []
    return SlideDeck.query.filter(SlideDeck.id.in_(ids)).order_by(SlideDeck.created_at.desc()).all()
