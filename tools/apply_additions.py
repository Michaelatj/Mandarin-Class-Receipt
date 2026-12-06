"""Merge hand-written additions into app/data/hsk<level>.json. Only EMPTY fields are filled, nothing is overwritten.
Additions live in tools/additions/<level>_<field>.txt, one line per word:
  words   :  n | hanzi=pinyin=arti ‖ hanzi=pinyin=arti
  note    :  n | text
  history :  n | text
Run:  python tools/apply_additions.py   (validates, then writes)"""
import json, re, sys, glob, os
ROOT = os.path.join(os.path.dirname(__file__), '..', 'app', 'data')
TONE = re.compile(r"[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]")
def load(lv): return json.load(open(f'{ROOT}/hsk{lv}.json', encoding='utf-8'))
def parse(path, field):
    out = {}
    for ln, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'): continue
        n, _, body = line.partition('|')
        n = int(n.strip()); body = body.strip()
        if field == 'words':
            items = []
            for part in body.split('‖'):
                bits = [b.strip() for b in part.strip().split('=')]
                if len(bits) != 3 or not all(bits): raise SystemExit(f'{path}:{ln} bad word item {part!r}')
                items.append(bits)
            out[n] = items
        else:
            out[n] = body
    return out
def main():
    problems, changed = [], {}
    for lv in (1, 2, 3, 4):
        data = load(lv); byn = {e['n']: e for e in data}; filled = {'words': 0, 'note': 0, 'history': 0}
        for field in ('words', 'note', 'history'):
            for path in sorted(glob.glob(f'{os.path.dirname(__file__)}/additions/{lv}_{field}*.txt')):
                for n, val in parse(path, field).items():
                    e = byn.get(n)
                    if not e: problems.append(f'HSK{lv} #{n}: no such word'); continue
                    if e.get(field): continue          # never overwrite
                    if field == 'words':
                        for h, py, ar in val:
                            if not re.search(r"[a-zA-Zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]", py): problems.append(f'HSK{lv} #{n} {h}: pinyin looks empty')
                            if not any(ch in h for ch in e['hanzi']) and h not in ('它','她','里边','好朋友'):
                                problems.append(f'HSK{lv} #{n} {e["hanzi"]}: example "{h}" does not contain the word (check)')
                    if field != 'words' and len(val) < 20: problems.append(f'HSK{lv} #{n}: {field} very short')
                    e[field] = val; filled[field] += 1
        changed[lv] = filled
        if '--dry' not in sys.argv and any(filled.values()):
            json.dump(data, open(f'{ROOT}/hsk{lv}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('filled:', changed)
    for p in problems: print('CHECK', p)
if __name__ == '__main__': main()
