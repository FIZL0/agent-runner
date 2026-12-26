# B1242: an answered-elsewhere question minimizes to a chip

Followed the person's "do this instead": the closed card (F758) now shows open, then after 4 s minimizes to a chip on the
session's chip row (question shortened to 40 chars + `·` + the pick), like the task card (F584a/F685). The chip's tap opens
it again (stays open), the card's head minimizes it; the ✕ stays (the task card keeps one too).

- `agent_runner/page/090-chats_tail.js`: `QSHUT` state, `qshutShort`, chip in `closedCard`, click handler for data-qsopen/data-qsmin.
- `agent_runner/page/090-chats_sess.js` (one line, outside the brief's file list): `sessRow` puts the chip on the chip row.
- `095-question.css`: head button and chip styles; `docs/style/parts.md`: rule "Answered question".
- `tests/test_web_question_closed.py` new; `tests/test_web_chats_task.py` source-text check updated to the new line.

Decision: it folds while the chat is open (B1077 keeps the task card from folding mid-open); the brief asks for exactly that.

## Reproduced
New test run on main's closedCard, before the fix:
```
  FAIL later it is a chip
  FAIL the chip: the question, shortened, and the pick
  FAIL a redraw is asked for when it minimizes
  FAIL its head minimizes it again
```
(The test's tap stub first had a bug; fixed, after the code change all checks pass.) After the fix: all checks passed.

## Not verified
- No screenshot of the chip in a real chat: making a live chat with a DECIDE answered from Needs you needs a running control
  session; the markup reuses the existing `.chip` and `.ell` styles. Checked through the node-driven test only.
