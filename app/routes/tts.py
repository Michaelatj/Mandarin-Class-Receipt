"""routes/tts.py - Mandarin read-aloud made on the server, for phones that have no Chinese voice.

GET /tts?q=<Chinese text>[&v=tw-f|tw-m][&r=slow]  ->  audio/mpeg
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
# Taiwan Mandarin voices for the "Speaking in real life" lessons. Only these names are accepted, so the
# query string can never choose an arbitrary voice or rate.
VOICES = {"tw-f": "zh-TW-HsiaoChenNeural", "tw-m": "zh-TW-YunJheNeural"}
RATES = {"slow": "-35%"}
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


def _pick(v, r):
    """(voice, rate) for the v and r query values; anything unknown falls back to the normal voice and speed."""
    return VOICES.get(v or "", VOICE), RATES.get(r or "", RATE)


async def _synth(text, voice=VOICE, rate=RATE):
    import edge_tts
    chunks = []
    async for part in edge_tts.Communicate(text, voice, rate=rate).stream():
        if part.get("type") == "audio":
            chunks.append(part["data"])
    return b"".join(chunks)


@tts_bp.route("/tts")
def tts():
    text = (request.args.get("q") or "").strip()
    if not text or len(text) > MAX_CHARS:
        abort(400)
    voice, rate = _pick(request.args.get("v"), request.args.get("r"))
    key = text if (voice, rate) == (VOICE, RATE) else f"{voice}|{rate}|{text}"   # the normal voice keeps its old cache keys
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, hashlib.sha256(key.encode("utf-8")).hexdigest() + ".mp3")
    if not os.path.exists(path):
        ip = (request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0]).strip()
        if _too_many(ip):
            abort(429)
        try:
            data = asyncio.run(_synth(text, voice, rate))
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
