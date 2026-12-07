# B1015: a DECIDE restating the question just answered shows no popup

- Reproduced: new test `test_restated_b1015` (tests/test_web_question.py) failed on main ("the restated question shows no popup").
- `chat_question.restates`: the last answer's DECIDE is dropped from `ask` when the person's message right before it
  answered (`answers`) the DECIDE before it, and at least half the new question's content words are in that earlier
  question, its options or the answer. A word heuristic: chosen because there is no other signal of "same subject".
- Control brief (guide_control.py): one sentence, act on the answer, never re-ask it.
- '[h/l]': came from 189-lazy.css's pressed-tab-group hint matching the question card and its option rows (both
  role=group with aria-pressed buttons); excluded `.qcard` and `.optrows`. That CSS file was not on the task's file list
  but is where the text came from.

Next: if the word heuristic misses real restatements, compare against the answered question's option tasks instead.

**Not verified**: the [h/l] change in a real browser with lazy mode on (checked only by the CSS rule's text in the test).
