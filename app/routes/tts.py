"""routes/tts.py - Mandarin read-aloud made on the server, for phones that have no Chinese voice.

GET /tts?q=<Chinese text>  ->  audio/mpeg
Uses the free edge-tts package (Microsoft neural voice). No login needed (the audio element on a phone
may not send the session the way a page does), so abuse is limited instead: text is capped, each IP gets
a small number of NEW sentences per minute, and results are cached in /tmp.
"""
import asyncio
import hashlib
import logging
import os
import tempfile

import time

from flask import Blueprint, abort, request, send_file

logger = logging.getLogger(__name__)
tts_bp = Blueprint("tts", __name__)

VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-15%"
MAX_CHARS = 200
NEW_PER_MIN = 40
_hits = {}


def _too_many(ip):
    now = time.time()
    recent = [t for t in _hits.get(ip, []) if now - t < 60]
    if len(recent) >= NEW_PER_MIN:
        _hits[ip] = recent
        return True
    recent.append(now)
    _hits[ip] = recent
    return False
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
    text = (request.args.get("q") or "").strip()
    if not text or len(text) > MAX_CHARS:
        abort(400)
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, hashlib.sha256(text.encode("utf-8")).hexdigest() + ".mp3")
    if not os.path.exists(path):
        ip = (request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0]).strip()
        if _too_many(ip):
            abort(429)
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
