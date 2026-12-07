"""
services/slides_logic.py - checks and cleans the slide JSON a chatbot made for the teacher.

Slide types:
  title         title, subtitle
  conversation  title, scene, lines[{speaker, zh, pinyin, id}]      (Indonesian first, Mandarin on the next tap)
  material      title, points[{text, examples[{zh, pinyin, id}]}]   (explanation in Indonesian + Mandarin examples)
  vocab         title, items[{zh, pinyin, id}]
  story         title, paragraphs[{zh, pinyin, id}]                 (or "text" / "pinyin" / "meaning" as plain text)
  question      question, questionMeaning, options[], answer | answers[], explanation

Everything is cut to a safe length. Nothing here is trusted as HTML: the presenter page writes it with textContent.
"""

MAX_SLIDES = 60
MAX_LINES = 10          # conversation lines on one slide
MAX_POINTS = 8
MAX_EXAMPLES = 4
MAX_ITEMS = 16
MAX_PARAS = 12
TYPES = ("title", "conversation", "material", "vocab", "story", "question")


def _s(v, n=300):
    return v.strip()[:n] if isinstance(v, str) else ""


def _zh_item(raw, keys=("zh", "pinyin", "id")):
    raw = raw if isinstance(raw, dict) else {}
    return {k: _s(raw.get(k), 400) for k in keys}


def _split_lines(v):
    return [x.strip() for x in v.splitlines() if x.strip()] if isinstance(v, str) else []


def _story_paragraphs(raw):
    """Accept either a list of paragraphs or plain text (one paragraph per line)."""
    paras = raw.get("paragraphs")
    if isinstance(paras, list) and paras:
        return [_zh_item(p) for p in paras[:MAX_PARAS] if isinstance(p, dict) and _s(p.get("zh"))]
    zh = _split_lines(raw.get("text"))
    py = _split_lines(raw.get("pinyin"))
    idn = _split_lines(raw.get("meaning"))
    same = lambda xs: len(xs) == len(zh)
    return [{"zh": z[:400], "pinyin": py[i][:400] if same(py) else "", "id": idn[i][:400] if same(idn) else ""}
            for i, z in enumerate(zh[:MAX_PARAS])]


def _answers(raw, options):
    given = raw.get("answers") if isinstance(raw.get("answers"), list) else [raw.get("answer")]
    return [a for a in (_s(x, 300) for x in given) if a in options]


def _clean_slide(raw, n):
    """Return (slide, errors) for one raw slide. n is its 1-based position, for messages."""
    where = f"Slide {n}"
    if not isinstance(raw, dict):
        return None, [f"{where} must be an object."]
    kind = _s(raw.get("type"), 20).lower()
    if kind not in TYPES:
        return None, [f'{where}: "type" must be one of {", ".join(TYPES)}.']
    out, errs = {"type": kind, "title": _s(raw.get("title"), 200)}, []

    if kind == "title":
        out["subtitle"] = _s(raw.get("subtitle"), 300)
        out["zh"] = _s(raw.get("zh"), 100)
        if not out["title"]:
            errs.append(f'{where}: a title slide needs a "title".')

    elif kind == "conversation":
        lines = raw.get("lines")
        out["scene"] = _s(raw.get("scene"), 300)
        out["lines"] = []
        if not isinstance(lines, list) or not lines:
            errs.append(f'{where}: a conversation needs a "lines" list.')
        else:
            if len(lines) > MAX_LINES:
                errs.append(f"{where}: at most {MAX_LINES} lines on one slide, split the conversation into two slides.")
            for i, ln in enumerate(lines[:MAX_LINES], 1):
                item = _zh_item(ln, ("speaker", "zh", "pinyin", "id"))
                if not item["zh"]:
                    errs.append(f'{where}, line {i}: "zh" (the Chinese sentence) is missing.')
                out["lines"].append(item)

    elif kind == "material":
        points = raw.get("points")
        out["points"] = []
        if not isinstance(points, list) or not points:
            errs.append(f'{where}: material needs a "points" list.')
        else:
            for i, p in enumerate(points[:MAX_POINTS], 1):
                p = p if isinstance(p, dict) else {}
                exs = [_zh_item(e) for e in (p.get("examples") or [])[:MAX_EXAMPLES]
                       if isinstance(e, dict) and _s(e.get("zh"))] if isinstance(p.get("examples"), list) else []
                pt = {"text": _s(p.get("text"), 500), "examples": exs}
                if not pt["text"] and not exs:
                    errs.append(f'{where}, point {i}: needs "text" or "examples".')
                out["points"].append(pt)

    elif kind == "vocab":
        items = raw.get("items")
        out["items"] = []
        if not isinstance(items, list) or not items:
            errs.append(f'{where}: a vocab slide needs an "items" list.')
        else:
            for i, it in enumerate(items[:MAX_ITEMS], 1):
                item = _zh_item(it)
                if not item["zh"]:
                    errs.append(f'{where}, item {i}: "zh" is missing.')
                out["items"].append(item)

    elif kind == "story":
        out["paragraphs"] = _story_paragraphs(raw)
        if not out["paragraphs"]:
            errs.append(f'{where}: a story needs "paragraphs" (or a "text" in Chinese).')

    elif kind == "question":
        options = [o for o in (_s(x, 300) for x in (raw.get("options") or [])[:6]) if o] \
            if isinstance(raw.get("options"), list) else []
        out["question"] = _s(raw.get("question"), 500)
        out["questionMeaning"] = _s(raw.get("questionMeaning"), 500)
        out["options"] = options
        out["answers"] = _answers(raw, options)
        out["explanation"] = _s(raw.get("explanation"), 600)
        if not out["question"]:
            errs.append(f'{where}: the question text is missing.')
        if len(options) < 2:
            errs.append(f"{where}: a question needs at least 2 options.")
        elif not out["answers"]:
            errs.append(f'{where}: "answer" must be exactly one of the options.')
    return (None if errs else out), errs


def clean_deck(payload):
    """Return (deck, errors). deck is {"title", "description", "slides"} when errors is empty."""
    if not isinstance(payload, dict):
        return None, ["The slides must be a JSON object."]
    title = _s(payload.get("title"), 200)
    slides = payload.get("slides")
    errors = []
    if not title:
        errors.append('The deck needs a "title".')
    if not isinstance(slides, list) or not slides:
        return None, errors + ['The deck needs a "slides" list.']
    if len(slides) > MAX_SLIDES:
        errors.append(f"At most {MAX_SLIDES} slides in one deck.")
    cleaned = []
    for i, raw in enumerate(slides[:MAX_SLIDES], 1):
        slide, errs = _clean_slide(raw, i)
        errors += errs
        if slide:
            cleaned.append(slide)
    if errors:
        return None, errors
    return {"title": title, "description": _s(payload.get("description"), 500), "slides": cleaned}, []


def summary(slides):
    """{'conversation': 2, 'material': 3, ...} for the list page."""
    counts = {}
    for s in slides or []:
        counts[s.get("type")] = counts.get(s.get("type"), 0) + 1
    return counts
