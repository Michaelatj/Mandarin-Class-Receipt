"""Merge riddles into app/data/riddles<level>.json (dict: hanzi -> clue). Only words WITHOUT a riddle are filled.
Source: tools/additions/<level>_riddle*.txt, one line each:  hanzi | clue
Checks: the word exists in the level, the clue does not contain the answer, sensible length, no duplicates."""
import json, glob, os, sys
BASE = os.path.dirname(__file__)
DATA = os.path.join(BASE, '..', 'app', 'data')
def main():
    total = {}
    for lv in (1, 2, 3, 4):
        words = json.load(open(f'{DATA}/hsk{lv}.json', encoding='utf-8'))
        known = {e['hanzi'] for e in words}
        path = f'{DATA}/riddles{lv}.json'
        r = json.load(open(path, encoding='utf-8'))
        added, problems = 0, []
        for f in sorted(glob.glob(f'{BASE}/additions/{lv}_riddle*.txt')):
            for ln, line in enumerate(open(f, encoding='utf-8'), 1):
                line = line.strip()
                if not line or line.startswith('#'): continue
                h, _, clue = line.partition('|'); h, clue = h.strip(), clue.strip()
                if h not in known: problems.append(f'HSK{lv} {f}:{ln} unknown word {h!r}'); continue
                if h in r: continue
                if h in clue: problems.append(f'HSK{lv} {h}: clue contains the answer'); continue
                if not (25 <= len(clue) <= 200): problems.append(f'HSK{lv} {h}: clue length {len(clue)}')
                r[h] = clue; added += 1
        if '--dry' not in sys.argv and added:
            json.dump(r, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        left = sum(1 for e in words if e['hanzi'] not in r)
        total[lv] = (added, left)
        for p in problems: print('CHECK', p)
    print('added/left per level:', total)
if __name__ == '__main__': main()
