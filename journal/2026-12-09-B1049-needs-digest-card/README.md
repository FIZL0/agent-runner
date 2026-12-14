# B1049: Home's Needs you: a Close-only "Needs you: 1 item." card over "Nothing needs you."

The stray card is the daily digest card (099-digest.js, F655). It drew the snapshot's `needs_digest` as is: its count
is the server's list when the snapshot was taken, while the list under it is what the page shows now (items answered,
still sending or marked gone are taken off on the page). With no recommended answer the card has only Close.

Reproduced: `tools/lab.py` with a fixture whose `needs_digest` says 1 item and `needs` is empty
(before-stale.png: the Close-only "Needs you: 1 item." card). The live run's snapshot at the time had 26 needs and no
digest (before 9:00), so the person's picture was most likely the lab page or a page between snapshot and answer.

Fix: `digestShown` (099-digest.logic.js) recounts the card from the items shown; no card when none are shown or none
has a recommended answer (no Close-only card). Home's Needs you heading now carries the count of its items.
After: after-stale.png (no card, only what is listed), after-busy.png (17 items, heading "Needs you · 17", card with
Take all). Test: tests/test_digest.py, node on the page's logic.

Files differ from the brief's guess (050-home.js is Runner Home's All projects, 145-work.js the Work page; neither
draws this card).

**Not verified**: the person's exact page state behind their screenshot (no snapshot of it kept); only the lab copy.
