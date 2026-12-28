"""
services/pinyin_hints.py - pinyin for the exercise slides BEFORE the answer is shown.

A fill or reorder item only has the pinyin of the whole sentence. Showing that would give the answer away, so it is
cut here into syllables (one per Chinese character): for "fill" the blanked syllables are replaced with ＿＿, for
"reorder" every word chip gets its own syllables. It uses only the pinyin already in the deck. When the syllables
cannot be matched to the characters exactly, nothing is shown rather than something wrong.
"""
import re
import unicodedata

_CJK = re.compile(r"[\u3400-\u9fff]")
_ALNUM = re.compile(r"[0-9A-Za-z０-９Ａ-Ｚａ-ｚ]")
_SYL = re.compile(
    r"(?:(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?"
    r"(?:iang|iong|uang|iao|ueng|ang|eng|ing|ong|ai|ei|ao|ou|an|en|er|ia|ie|iu|in|ian|ua|uo|ue|ui|un|uai|uan|ve|a|o|e|i|u|v))$")


def _plain(text):
    """Tone marks removed, ü -> v, one output character for every input character."""
    out = []
    for ch in text:
        d = unicodedata.normalize("NFD", ch.lower())
        out.append("v" if d[0] == "u" and "\u0308" in d else d[0])
    return "".join(out)


def align(hanzi, pinyin):
    """[(start, end, first_char, n_chars)] - the span in pinyin of every syllable, or None."""
    chars = _CJK.findall(hanzi)
    pinyin = unicodedata.normalize("NFC", pinyin or "")
    words = [(m.start(), m.group()) for m in re.finditer(r"[a-z]+", _plain(pinyin))]
    if not chars or not words:
        return None
    dead = set()

    def walk(w, pos, i):
        if w == len(words):
            return [] if i == len(chars) else None
        if (w, pos, i) in dead or i >= len(chars):
            return None
        start, word = words[w]
        for end in range(min(len(word), pos + 7), pos, -1):
            syl = word[pos:end]
            # inside a word a syllable starting with a, o or e needs an apostrophe (which already splits the word)
            if pos and syl[0] in "aoe":
                continue
            options = []
            if _SYL.match(syl):
                options.append(1)
            if len(syl) > 1 and syl.endswith("r") and _SYL.match(syl[:-1]) and chars[i + 1:i + 2] == ["儿"]:
                options.insert(0, 2)                                     # erhua: "nǎr" is 哪儿
            for n in options:
                rest = walk(w + 1, 0, i + n) if end == len(word) else walk(w, end, i + n)
                if rest is not None:
                    return [(start + pos, start + end, i, n)] + rest
        dead.add((w, pos, i))
        return None

    return walk(0, 0, 0)


def fill_hint(item):
    """Pinyin of a fill sentence with the answer left blank, or ""."""
    zh, answer, pinyin = item.get("zh", ""), item.get("answer", ""), unicodedata.normalize("NFC", item.get("pinyin", ""))
    before, blank, after = zh.partition("＿＿")
    full = before + answer + after
    if not blank or not _CJK.search(answer) or _ALNUM.search(full):
        return ""
    units = align(full, pinyin)
    if not units:
        return ""
    first = len(_CJK.findall(before))
    last = first + len(_CJK.findall(answer))
    hit = [u for u in units if u[2] < last and u[2] + u[3] > first]
    return pinyin[:hit[0][0]] + "＿＿" + pinyin[hit[-1][1]:]


def chunk_pinyin(item):
    """One pinyin string per chunk of a reorder item, or []."""
    chunks, pinyin = item.get("chunks") or [], unicodedata.normalize("NFC", item.get("pinyin", ""))
    zh = item.get("zh") or "".join(chunks)
    if _CJK.findall("".join(chunks)) != _CJK.findall(zh) or _ALNUM.search(zh):
        return []
    units = align(zh, pinyin)
    if not units:
        return []
    out, i = [], 0
    for c in chunks:
        j = i + len(_CJK.findall(c))
        inside = [u for u in units if u[2] >= i and u[2] + u[3] <= j]
        if sum(u[3] for u in inside) != j - i:
            return []
        out.append(pinyin[inside[0][0]:inside[-1][1]].lower() if inside else "")
        i = j
    return out


def add_hints(slides):
    """A copy of the slides with "hintPinyin" (fill) and "chunksPinyin" (reorder) added."""
    out = []
    for s in slides or []:
        if s.get("type") == "fill":
            s = dict(s, items=[dict(it, hintPinyin=fill_hint(it)) for it in s.get("items", [])])
        elif s.get("type") == "reorder":
            s = dict(s, items=[dict(it, chunksPinyin=chunk_pinyin(it)) for it in s.get("items", [])])
        out.append(s)
    return out
