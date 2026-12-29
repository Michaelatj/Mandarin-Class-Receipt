"""
services/slides_logic.py - checks and cleans the slide JSON a chatbot made for the teacher.

Slide types (every slide may also have "titlePinyin" when its title is Chinese):
  title         title, zh, pinyin, subtitle
  vocab         title, items[{zh, pinyin, id, note}]
  material      title, points[{text, examples[{zh, pinyin, id}]}]      explanation in Indonesian + Mandarin examples
  pattern       title, formula, note, examples[{zh, pinyin, id}]        a sentence pattern shown as a formula
  conversation  title, scene, lines[{speaker, zh, pinyin, id}]          Indonesian first, Mandarin on the next tap
  story         title, paragraphs[{zh, pinyin, id}]                     (or "text" / "pinyin" / "meaning" as plain text)
  question      question, questionPinyin, questionMeaning, options[{zh, pinyin, id}], answer, explanation
  fill          title, instruction, items[{zh with ＿＿, pinyin, id, answer}]
  reorder       title, instruction, items[{chunks[], zh, pinyin, id}]    scrambled words, the sentence on the next tap
  match         title, instruction, pairs[{zh, pinyin, id}]              Chinese on the left, shuffled meanings on the right

Pinyin and Indonesian meanings are always kept in their own fields (never inside the Chinese text), so the presenter
can hide each of them. Old decks that wrote "饭馆 (fànguǎn)" in one string are split automatically.
Everything is cut to a safe length. Nothing here is trusted as HTML: the presenter page writes it with textContent.
"""
import re

MAX_SLIDES = 60
MAX_LINES = 10          # conversation lines on one slide
MAX_POINTS = 8
MAX_EXAMPLES = 4
MAX_ITEMS = 16          # vocab
MAX_PARAS = 12
MAX_FILL = 8
MAX_REORDER = 6
MIN_CHUNKS, MAX_CHUNKS = 2, 8
MIN_PAIRS, MAX_PAIRS = 3, 6
TYPES = ("title", "conversation", "material", "pattern", "vocab", "story", "question", "fill", "reorder", "match")

_TONE = "āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ"
_CJK = re.compile(r"[\u4e00-\u9fff]")
_PY_TAIL = re.compile(r"^(?P<zh>.*?)\s*[（(]\s*(?P<py>[^()（）]+?)\s*[)）]\s*$", re.S)
_BLANK = re.compile(r"[＿_]{2,}|（\s*）|\(\s*\)")


def _s(v, n=300):
    return v.strip()[:n] if isinstance(v, str) else ""


def _looks_like_pinyin(t):
    t = t.lower()
    return any(c in _TONE for c in t) or re.search(r"[a-zü]+[1-5]\b", t) is not None


def split_pinyin(text):
    """'饭馆 (fànguǎn)' -> ('饭馆', 'fànguǎn'). Text without pinyin in brackets at the end comes back unchanged."""
    text = (text or "").strip()
    m = _PY_TAIL.match(text)
    if m and _CJK.search(m.group("zh")) and _looks_like_pinyin(m.group("py")):
        return m.group("zh").strip(), m.group("py").strip()
    return text, ""


IMAGE_TYPES = ("title", "vocab", "material", "pattern", "conversation", "story", "question")     # the slide types that may carry a picture
IMAGE_POSITIONS = ("kanan", "bawah", "penuh")


def image_name(text):
    """'HP di Meja.JPG' -> 'hp-di-meja', so a file name and the name in the slide always match."""
    text = re.sub(r"\.(jpe?g|png|webp|gif)$", "", (text or "").strip(), flags=re.I)
    return re.sub(r"[\W_]+", "-", text.lower()).strip("-")[:60].strip("-")


def _image(raw):
    """{"name", "position", "desc"} or None. A plain string is the name."""
    raw = {"name": raw} if isinstance(raw, str) else raw
    if not isinstance(raw, dict):
        return None
    name = image_name(_s(raw.get("name"), 100))
    if not name:
        return None
    pos = _s(raw.get("position"), 10).lower()
    return {"name": name, "position": pos if pos in IMAGE_POSITIONS else "kanan", "desc": _s(raw.get("desc"), 200)}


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


def _question(raw, where, errs):
    """Question text, options and answer, each with pinyin and meaning in their own field."""
    q, qpy = split_pinyin(_s(raw.get("question"), 500))
    out = {"question": q, "questionPinyin": _s(raw.get("questionPinyin"), 500) or qpy,
           "questionMeaning": _s(raw.get("questionMeaning"), 500), "options": [], "optionsPinyin": [], "optionsMeaning": []}
    raw_opts = raw.get("options") if isinstance(raw.get("options"), list) else []
    for o in raw_opts[:6]:
        if isinstance(o, dict):
            zh = _s(o.get("zh") or o.get("text") or o.get("option"), 300)
            py, idn = _s(o.get("pinyin"), 300), _s(o.get("id") or o.get("meaning"), 300)
            if not py:
                zh, py = split_pinyin(zh)
        else:
            (zh, py), idn = split_pinyin(_s(o, 300)), ""
        if zh:
            out["options"].append(zh); out["optionsPinyin"].append(py); out["optionsMeaning"].append(idn)

    given = raw.get("answers") if isinstance(raw.get("answers"), list) else [raw.get("answer")]
    answers = []
    for g in given:
        g = _s(g, 300)
        if re.fullmatch(r"[A-Fa-f]", g) and ord(g.upper()) - 65 < len(out["options"]):
            g = out["options"][ord(g.upper()) - 65]          # "B" means the second option
        else:
            g = split_pinyin(g)[0]
        if g in out["options"] and g not in answers:
            answers.append(g)
    out["answers"] = answers
    out["explanation"] = _s(raw.get("explanation"), 600)
    if not out["question"]:
        errs.append(f"{where}: the question text is missing.")
    if len(out["options"]) < 2:
        errs.append(f"{where}: a question needs at least 2 options.")
    elif not answers:
        errs.append(f'{where}: "answer" must be one of the options.')
    return out


def _clean_slide(raw, n):
    """Return (slide, errors) for one raw slide. n is its 1-based position, for messages."""
    where = f"Slide {n}"
    if not isinstance(raw, dict):
        return None, [f"{where} must be an object."]
    kind = _s(raw.get("type"), 20).lower()
    if kind not in TYPES:
        return None, [f'{where}: "type" must be one of {", ".join(TYPES)}.']
    out, errs = {"type": kind, "title": _s(raw.get("title"), 200), "titlePinyin": _s(raw.get("titlePinyin"), 200)}, []

    if kind == "title":
        out["subtitle"] = _s(raw.get("subtitle"), 300)
        out["zh"] = _s(raw.get("zh"), 100)
        out["pinyin"] = _s(raw.get("pinyin"), 200)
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
                exs = [_zh_item(e) for e in p.get("examples")[:MAX_EXAMPLES] if isinstance(e, dict) and _s(e.get("zh"))] \
                    if isinstance(p.get("examples"), list) else []
                pt = {"text": _s(p.get("text"), 500), "examples": exs}
                if not pt["text"] and not exs:
                    errs.append(f'{where}, point {i}: needs "text" or "examples".')
                out["points"].append(pt)

    elif kind == "pattern":
        out["formula"] = _s(raw.get("formula"), 200)
        out["note"] = _s(raw.get("note"), 500)
        exs = raw.get("examples")
        out["examples"] = [_zh_item(e) for e in exs[:MAX_EXAMPLES] if isinstance(e, dict) and _s(e.get("zh"))] if isinstance(exs, list) else []
        if not out["formula"]:
            errs.append(f'{where}: a pattern slide needs a "formula", for example "S + 想 + V".')
        if not out["examples"]:
            errs.append(f'{where}: a pattern slide needs at least one example.')

    elif kind == "vocab":
        items = raw.get("items")
        out["items"] = []
        if not isinstance(items, list) or not items:
            errs.append(f'{where}: a vocab slide needs an "items" list.')
        else:
            for i, it in enumerate(items[:MAX_ITEMS], 1):
                item = _zh_item(it, ("zh", "pinyin", "id", "note"))
                if not item["zh"]:
                    errs.append(f'{where}, item {i}: "zh" is missing.')
                out["items"].append(item)

    elif kind == "story":
        out["paragraphs"] = _story_paragraphs(raw)
        if not out["paragraphs"]:
            errs.append(f'{where}: a story needs "paragraphs" (or a "text" in Chinese).')

    elif kind == "question":
        out.update(_question(raw, where, errs))

    elif kind == "fill":
        out["instruction"] = _s(raw.get("instruction"), 300)
        out["items"] = []
        items = raw.get("items")
        if not isinstance(items, list) or not items:
            errs.append(f'{where}: a fill slide needs an "items" list.')
        else:
            for i, it in enumerate(items[:MAX_FILL], 1):
                item = _zh_item(it, ("zh", "pinyin", "id", "answer"))
                item["zh"] = _BLANK.sub("＿＿", item["zh"])
                if "＿＿" not in item["zh"]:
                    errs.append(f'{where}, item {i}: the Chinese sentence needs a blank written as ＿＿.')
                if not item["answer"]:
                    errs.append(f'{where}, item {i}: "answer" is missing.')
                out["items"].append(item)

    elif kind == "reorder":
        out["instruction"] = _s(raw.get("instruction"), 300)
        out["items"] = []
        items = raw.get("items")
        if not isinstance(items, list) or not items:
            errs.append(f'{where}: a reorder slide needs an "items" list.')
        else:
            for i, it in enumerate(items[:MAX_REORDER], 1):
                it = it if isinstance(it, dict) else {}
                chunks = [c for c in (_s(x, 60) for x in (it.get("chunks") or [])[:MAX_CHUNKS]) if c] if isinstance(it.get("chunks"), list) else []
                if len(chunks) < MIN_CHUNKS:
                    errs.append(f'{where}, item {i}: "chunks" needs at least {MIN_CHUNKS} words in the right order.')
                out["items"].append({"chunks": chunks, "zh": _s(it.get("zh"), 300) or "".join(chunks),
                                     "pinyin": _s(it.get("pinyin"), 400), "id": _s(it.get("id"), 400)})

    elif kind == "match":
        out["instruction"] = _s(raw.get("instruction"), 300)
        pairs = raw.get("pairs")
        out["pairs"] = []
        if not isinstance(pairs, list) or len(pairs) < MIN_PAIRS:
            errs.append(f'{where}: a match slide needs at least {MIN_PAIRS} "pairs".')
        else:
            for i, p in enumerate(pairs[:MAX_PAIRS], 1):
                item = _zh_item(p)
                if not item["zh"] or not item["id"]:
                    errs.append(f'{where}, pair {i}: needs "zh" and "id" (the meaning).')
                out["pairs"].append(item)
    if kind in IMAGE_TYPES and _image(raw.get("image")):
        out["image"] = _image(raw.get("image"))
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


# ---------------------------------------------------------------------------------------------------------------
# What a student gets. The teacher can switch pinyin, Indonesian meanings and answers off. This is done HERE, on the
# server, by removing the data, so a student cannot read it by opening the browser's developer tools.
# ---------------------------------------------------------------------------------------------------------------
import copy
import random

from .pinyin_hints import add_hints


def _scramble(items, rnd):
    """A shuffled copy that is never in the original order."""
    items = list(items)
    if len(items) < 2:
        return items
    for _ in range(12):
        out = items[:]
        rnd.shuffle(out)
        if out != items:
            return out
    return items[1:] + items[:1]


def _drop(items, *keys):
    for it in items:
        for k in keys:
            it.pop(k, None)


def for_student(slides, pinyin=True, meaning=True, answers=False, seed=0):
    """Return a copy of the slides with everything the teacher switched off removed."""
    out = []
    for n, s in enumerate(copy.deepcopy(add_hints(slides))):
        kind = s.get("type")
        rnd = random.Random(f"{seed}-{n}")
        if not pinyin:
            s.pop("titlePinyin", None)

        if kind == "title":
            if not pinyin:
                s.pop("pinyin", None)

        elif kind == "vocab":
            if not pinyin: _drop(s.get("items", []), "pinyin")
            if not meaning: _drop(s.get("items", []), "id")

        elif kind in ("material", "pattern"):
            groups = [p.get("examples", []) for p in s.get("points", [])] if kind == "material" else [s.get("examples", [])]
            for g in groups:
                if not pinyin: _drop(g, "pinyin")
                if not meaning: _drop(g, "id")

        elif kind == "conversation":
            if not pinyin: _drop(s.get("lines", []), "pinyin")
            if not meaning: _drop(s.get("lines", []), "id")

        elif kind == "story":
            if not pinyin: _drop(s.get("paragraphs", []), "pinyin")
            if not meaning: _drop(s.get("paragraphs", []), "id")

        elif kind == "question":
            if not pinyin:
                # decks made before pinyin had its own field wrote it inside the text: "饭馆 (fànguǎn)"
                s["question"] = split_pinyin(s.get("question", ""))[0]
                s["options"] = [split_pinyin(o)[0] for o in s.get("options", [])]
                s["answers"] = [split_pinyin(a)[0] for a in s.get("answers", [])]
                s.pop("questionPinyin", None); s.pop("optionsPinyin", None)
            if not meaning:
                s.pop("questionMeaning", None); s.pop("optionsMeaning", None)
            if not answers:
                s.pop("answers", None); s.pop("explanation", None)

        elif kind == "fill":
            if not answers:
                _drop(s.get("items", []), "answer", "pinyin")     # full pinyin gives it away, "hintPinyin" has a blank
            if not pinyin: _drop(s.get("items", []), "pinyin", "hintPinyin")
            if not meaning: _drop(s.get("items", []), "id")

        elif kind == "reorder":
            for i, it in enumerate(s.get("items", [])):
                if not pinyin:
                    it.pop("pinyin", None); it.pop("chunksPinyin", None)
                if not meaning:
                    it.pop("id", None)
                if not answers:
                    chunks = it.get("chunks", [])
                    py = it.get("chunksPinyin") or [""] * len(chunks)
                    mixed = _scramble(list(zip(chunks, py)), random.Random(f"{seed}-{n}-{i}"))
                    it["chunks"] = [c for c, _ in mixed]
                    if it.get("chunksPinyin"):
                        it["chunksPinyin"] = [p for _, p in mixed]
                    it["scrambled"] = True                                   # the page must not shuffle again
                    for k in ("zh", "pinyin"):
                        it.pop(k, None)

        elif kind == "match":
            pairs = s.get("pairs", [])
            if not answers:
                right = [p.get("id", "") for p in pairs]
                s["left"] = [{"zh": p.get("zh", ""), **({"pinyin": p["pinyin"]} if pinyin and p.get("pinyin") else {})} for p in pairs]
                s["right"] = _scramble(right, rnd)
                s.pop("pairs", None)                                         # no list that pairs a word with its meaning
            elif not pinyin:
                _drop(pairs, "pinyin")
        out.append(s)
    return out
