# Update notes (Bonus Courses)

## Keyboard
- All words popup: Left/Right = previous/next word (respects the search filter), Home/End, Esc closes; swipe on phones; arrow buttons + "12 / 300" counter.
- Word list (a row open): Left/Right open previous/next word.
- Flashcards: Left/Right = previous/next, Space or Up/Down = flip (no need to click the card first).
- Games: keys 1-4 pick an answer / story choice / racing level; Left = previous story scene; Enter starts.
- Search results: Down/Up move through hits, Esc clears.

## Bugs fixed
- Flashcards tab on theme pages never started the deck (startPractice was out of scope).
- Next answer flashed while a flipped card turned back.
- Page reloaded itself when another device changed "mastered" marks; now updates in place.
- Unreadable text: white on green/gold in Night, Forest dark, Chinese dark; light game tiles; Forest grey text.
- Riddle/Fill in a theme with too few items left an empty game frame + browser alert; now greyed out + in-app dialog.

## Insights (teacher tab)
New table `hsk_word_stat` (created automatically by db.create_all). New cards: Bonus Courses progress per level, words students miss most, game popularity, unlocked-but-never-opened. Only grouped queries, runs only when the Insights tab is opened.

## Deploy
Just redeploy. No manual migration needed.

## Content completeness (round 2)
All 2,000 words now have: components, memory trick, example sentence, **example words (185 added)**, **usage note (440 added)**, and **origin/etymology for every single-character word (440 added)**.
Source files: `tools/additions/*.txt`; merged with `python tools/apply_additions.py` (fills only empty fields, never overwrites). Etymologies marked "diduga/diperdebatkan" are uncertain in the literature; review before using as authoritative.


## Riddles (round 3)
All 2,000 words now have a riddle (1,994 unique characters/words; 6 words share the same hanzi and share one riddle).
Added 1,263 riddles: HSK 1 +163, HSK 2 +91, HSK 3 +291 (141+149), HSK 4 +718.
Source: `tools/additions/<level>_riddle*.txt`, merged with `python tools/apply_riddles.py` (fills only words without a riddle; checks the clue does not contain the answer).
Every theme in every level now has at least 5 riddles, so the Riddle game is available everywhere.
