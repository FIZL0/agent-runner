# B956: an answered question leaves the chat's question tray at once

Next: try it on a phone in a chat with two or three questions open; pick one, check the Undo strip reads well.

## Did
- Reproduced first: new `test_answered_leaves_tray_b956` in tests/test_web_home.py failed on main's code:
  `got [2, True, True, True] want [2, False, True, False]` (the 'Answered:' card was still in the row) and count `'1 of 3'` instead of `'1 of 2'`.
- Fix: `questionRowAsks` drops the held question; `questionCard` draws a one-line Undo strip (`questionUndoHTML`, `.qundo`)
  above the questions still open; Undo brings the card back. `questionAnsweredHTML` is gone. Same test now passes.
- F534's test (tests/test_web_question_answer_each.py) expected the Answered card; updated to the new behaviour.
- STYLE.md: Question row and Popup bar lines say so.
- The B957 fix and test landed in the same commit, since both tests sit in tests/test_web_home.py and the gate runs it whole.

## Not verified
- Not looked at in a real browser (no screenshot): the harness is node with string HTML. The strip's look is CSS only.
- A single question (not one of several) keeps its old one-row "Sending … Undo" card: the brief is about the tray of several.
