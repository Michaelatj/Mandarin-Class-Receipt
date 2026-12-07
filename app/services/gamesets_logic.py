"""
services/gamesets_logic.py - checks and cleans the word list a chatbot made for a game set.

A word is {hanzi, pinyin, arti, sentence: [zh, pinyin, indonesian], riddle}. Only hanzi, pinyin and arti are
required. A sentence is kept only when it contains the word (the "fill the blank" game needs that).
The cleaned words get the same fields as the HSK lists, plus n (1, 2, 3 ...), so the existing games run on them.
"""
MIN_WORDS = 6
MAX_WORDS = 60


def _s(v, n):
    return v.strip()[:n] if isinstance(v, str) else ""


def clean_set(payload):
    """Return (set, errors); set is {"title", "description", "words"} when there are no errors."""
    if not isinstance(payload, dict):
        return None, ["The game set must be a JSON object."]
    errors = []
    title = _s(payload.get("title"), 200)
    if not title:
        errors.append('The set needs a "title".')
    raw = payload.get("words")
    if not isinstance(raw, list) or not raw:
        return None, errors + ['The set needs a "words" list.']
    if len(raw) > MAX_WORDS:
        errors.append(f"At most {MAX_WORDS} words in one set.")

    words, seen = [], set()
    for i, w in enumerate(raw[:MAX_WORDS], 1):
        w = w if isinstance(w, dict) else {}
        hanzi, pinyin, arti = _s(w.get("hanzi"), 30), _s(w.get("pinyin"), 100), _s(w.get("arti"), 200)
        miss = [k for k, v in (("hanzi", hanzi), ("pinyin", pinyin), ("arti", arti)) if not v]
        if miss:
            errors.append(f"Word {i}: {', '.join(miss)} missing.")
            continue
        if hanzi in seen:
            continue                      # the same word twice is simply dropped
        seen.add(hanzi)
        sent = w.get("sentence")
        sentence = [_s(x, 300) for x in sent[:3]] if isinstance(sent, list) else []
        if len(sentence) != 3 or not sentence[0] or hanzi not in sentence[0]:
            sentence = []
        words.append({"n": len(words) + 1, "hanzi": hanzi, "pinyin": pinyin, "arti": arti, "theme": "set",
                      "parts": "", "trick": "", "sentence": sentence, "riddle": _s(w.get("riddle"), 400)})
    if not errors and len(words) < MIN_WORDS:
        errors.append(f"A game set needs at least {MIN_WORDS} different words (found {len(words)}).")
    if errors:
        return None, errors
    return {"title": title, "description": _s(payload.get("description"), 500), "words": words}, []
