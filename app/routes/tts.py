"""routes/tts.py - Mandarin read-aloud made on the server, for phones that have no Chinese voice.

GET /tts?q=<Chinese text>  ->  audio/mpeg
Uses the free edge-tts package (Microsoft neural voice). Needs a logged-in user, text is capped,
and every result is cached in /tmp so the same sentence is only made once per server instance.
"""
import asyncio
import hashlib
import logging
import os
import tempfile

from flask import Blueprint, abort, request, send_file
from flask_login import current_user

logger = logging.getLogger(__name__)
tts_bp = Blueprint("tts", __name__)

VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-15%"
MAX_CHARS = 200
CACHE_DIR = os.path.join(tempfile.gettempdir(), "mcr_tts")


async def _synth(text):
    import edge_tts
    chunks = []
    async for part in edge_tts.Communicate(text, VOICE, rate=RATE).stream():
        if part.get("type") == "audio":
            chunks.append(part["data"])
    return b"".join(chunks)


@tts_bp.route("/tts")
def tts():
    if not current_user.is_authenticated:
        abort(401)
    text = (request.args.get("q") or "").strip()
    if not text or len(text) > MAX_CHARS:
        abort(400)
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, hashlib.sha256(text.encode("utf-8")).hexdigest() + ".mp3")
    if not os.path.exists(path):
        try:
            data = asyncio.run(_synth(text))
        except Exception:
            logger.exception("tts failed")
            abort(502)
        if not data:
            abort(502)
        with open(path, "wb") as f:
            f.write(data)
    resp = send_file(path, mimetype="audio/mpeg", conditional=True)
    resp.headers["Cache-Control"] = "private, max-age=86400"
    return resp
