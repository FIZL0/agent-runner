# B1000: swipe between several open decisions in a chat

Next: try it on the phone with two questions in one chat; if a finger swipe still does not move the row, capture it on the iPhone (Safari remote inspector).

## What I did
- Reproduced on main with new tests (before.txt): no ‹ › arrows, no way to step on the minimized line (it always said "1 of N" and named the first question).
- Likely cause of the dead swipe: every `.qcard` has `overscroll-behavior: contain` with `overflow-y: auto` (so x is a scroll container too); a sideways swipe or trackpad scroll that starts on a card was contained by the card and never chained to the row `.qswipe`. Fix: cards in the row set `overflow-x: hidden; overscroll-behavior-x: auto` (contain stays for up and down). The page test checks the computed value.
- Added ‹ › (`questionNavHTML`) beside the count in the row and on the minimized line; disabled at the ends, none with one question. Stepping on the minimized line changes which question it names and closes (✕), while minimise/show still name the row as one; the row opens on the question stepped to (`QSTEP`).
- After: `python3 tests/test_web_question_row.py` passes (unit + headless Chromium at 390px: › click scrolls the row to card 2, count "2 of 3", ‹ enabled).

## Tried that failed
- The Chromium › click check first failed: a smooth scroll does not run under headless virtual time (rowX 342, scrollLeft 0). The page test now runs Chromium with `--force-prefers-reduced-motion`, so the step is instant; three runs pass. (An earlier "pass" was a hidden TypeError in the check itself.)

## Not verified
- A real finger swipe on a phone and a real trackpad: headless Chromium cannot make native touch/wheel scroll here, so the chaining fix is checked only by its computed style. reproduced: partly (the arrow/min-line lack yes; the swipe only by cause).
