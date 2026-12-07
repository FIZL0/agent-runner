# B1012 Toast at the top, in the app's look, plain answer words

Next: none.

- Reproduced first: new tests/test_answer_toast.py failed on main's code (toast at the bottom, inverted colours, no two-line cut, no slide; an answer's toast was "D3 answered (<the whole answer text>): a run starts it"). Output in before.txt.
- Fix: `.toast` in 060-shared.css is now a `--surface` card at top:56px + safe-area top, `--accent` left edge (`--bad` for a failure), two-line clamp with ellipsis; 150-shared.css slides it down on `--dur` (reduced motion already turns animation off). `toast()` sets the full text as title.
- `answer()` notes the TODO ids before the plan command; tasks it queued make the toast "Queued F665 Title, F666 Title" (`answer_said`), else a long quoted answer (over 40 chars) is dropped from the words.
- Tried: plain padding with the line clamp let the third line peek in the bottom padding (seen in a screenshot); fixed with a 9px surface-coloured border and the `--line` outline as a box-shadow ring.
- After: tests pass; after-390.png (headless shot at 390px, dark) shows the toast under the top bar, two lines, ellipsis.
- Decision: the top offset is a fixed 56px (top bar height) rather than measured, since the toast is one fixed element for every view.

**Not verified**
- On a real phone with a notch (safe-area): no device used; the CSS uses env(safe-area-inset-top).
- Whether a real DECIDE's answer in production queues the tasks within the same `plan confirm` call (if a later session queues them, the toast falls back to "D3 answered: a run starts it").
- Review: fixed the fallback to drop the exact long answer (parentheses inside it too) and a stray CHANGELOG blank line. before.txt was taken with an earlier draft of the test whose answer_said check used another signature; its position/look failures and the queued-titles failure are the same checks as committed. --surface is the card surface token (there is no --bg2); calm()/reduced motion is covered by the existing prefers-reduced-motion rule.
