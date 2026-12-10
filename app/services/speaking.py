"""
services/speaking.py - the "Speaking in real life (Taiwan)" lessons of the Bonus Courses.

One JSON file per HSK level (app/data/speaking_tw<level>.json). Each lesson has a dialogue, key phrases, a table of
Taiwan vs Beijing words, accent tips, culture tips and a speaking task. Characters are Traditional (tw) with the
Simplified form (cn) next to them; pinyin follows Taiwan Mandarin. A missing or broken file just means "no lessons".
"""
import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=8)
def load(level):
    try:
        with open(DATA_DIR / f"speaking_tw{level}.json", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"level": level, "intro": "", "lessons": []}
    lessons = [l for l in data.get("lessons", [])
               if isinstance(l, dict) and l.get("id") and isinstance(l.get("dialogue"), list) and l["dialogue"]]
    return {"level": level, "intro": str(data.get("intro", "")), "lessons": lessons}


def get(level, lesson_id):
    return next((l for l in load(level)["lessons"] if l["id"] == lesson_id), None)


def neighbours(level, lesson_id):
    """(previous lesson, next lesson) of the same level, either may be None."""
    items = load(level)["lessons"]
    for i, l in enumerate(items):
        if l["id"] == lesson_id:
            return (items[i - 1] if i else None), (items[i + 1] if i + 1 < len(items) else None)
    return None, None


def cheat_sheet(level):
    """Every Taiwan vs Beijing word pair of the level in one list, each pair once."""
    seen, rows = set(), []
    for l in load(level)["lessons"]:
        for v in l.get("vs", []):
            key = (v.get("tw"), v.get("cn"))
            if key in seen or v.get("tw") == v.get("cn") and v.get("tw_py") == v.get("cn_py"):
                continue
            seen.add(key)
            rows.append(dict(v, lesson=l["id"], lesson_title=l.get("title", "")))
    return rows
