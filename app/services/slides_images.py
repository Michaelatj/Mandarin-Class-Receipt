"""
services/slides_images.py - pictures on slides: storing them and putting their address into the slides.
"""
from datetime import datetime

from flask import url_for

from .. import db
from ..models import SlideImage

MAX_IMAGE_BYTES = 700_000          # the page shrinks pictures to 1280px first, which gives 50 to 300 KB
MAX_IMAGES_PER_DECK = 80


def sniff(data):
    """The real type of the file, from its first bytes. SVG and everything else is refused."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def by_name(deck_id):
    return {i.name: i for i in SlideImage.query.filter_by(deck_id=deck_id).all()}


def url_of(image):
    return url_for("slides.image", deck_id=image.deck_id, image_id=image.id,
                   v=int((image.updated_at or datetime.utcnow()).timestamp()))


def save(deck_id, name, data, mime):
    row = SlideImage.query.filter_by(deck_id=deck_id, name=name).first()
    if not row:
        row = SlideImage(deck_id=deck_id, name=name)
        db.session.add(row)
    row.data, row.mime, row.updated_at = data, mime, datetime.utcnow()
    return row


def drop_unused(deck_id, slides):
    used = {s["image"]["name"] for s in slides if s.get("image")}
    for row in SlideImage.query.filter_by(deck_id=deck_id).all():
        if row.name not in used:
            db.session.delete(row)


def with_urls(deck_id, slides, student):
    """A copy of the slides with image["url"]. A student gets only the address: a name like "restoran" could give
    an answer away, and a picture that is not uploaded yet is left out."""
    images = by_name(deck_id)
    out = []
    for s in slides:
        pic = s.get("image")
        if pic:
            s = dict(s)
            row = images.get(pic["name"])
            url = url_of(row) if row else ""
            if not student:
                s["image"] = dict(pic, url=url)
            elif url:
                s["image"] = {"url": url, "position": pic.get("position", "kanan")}
            else:
                del s["image"]
        out.append(s)
    return out
