# B1301 Run card buttons never move when pressed

## Reproduced (before, on main d6281497c)
New page test `test_buttons_still_b1301` in tests/test_web_control_press.py (real page, headless Chromium, 390px)
presses Pause, Go on, a failure and three quick Slot -1 presses and compares every Run card button's box.
Run against the unchanged page code it failed 17 checks, e.g. (before.txt):
- every button keeps its box: pause sending (buttons moved down: a 'sending' outbox card above them)
- no outbox card on the Run card (got 1..6)
- no sending pill for a run control
- every button keeps its box: stopping (Stop -> Take the stop back changed widths, Force stop wrapped)
- the state line says 5 to 2 slots… (it said 'Removing a slot…')
(That first run's driver also read the rolled text and had no 'ok' act mode; I fixed the driver after, the
failures above are from the page code, not the driver.)

## Fix
- 070-plan.js controlsCard: no obCards(obRun); each button holds its twin's words unseen (CSS grid stack) so the
  box is the widest of the two; busy mark covers the twin key; state line shows the held mark alone, one line
  (nowrap, ellipsis); heldErr and a new one-line failure (`ctlfail`, Retry/Discard) go under the buttons.
- 033-control.logic.js: slot presses mark '5 to 2 slots…'.
- 020-live.js: the pill leaves out run controls sending under 5 s or failed; a failed run control opens no Outbox
  popup and no toast (the card line says it).
- docs/style/instant-feedback.md rule.

## After
Same test passes. Screenshots at 390px light and dark: after-390.png, after-390-dark.png (failure line + 3 slot
presses held): buttons in place, no overflow.

## Not verified
- On a real phone: only headless Chromium at 390px here (no phone attached for this project).

## Re-land (2026-12-30)
The first landing failed the merge gate on a leftover process (ledger). Cherry-picked the work onto current main (after C121 split 070-plan.js; it applied clean). test_web_control_press, test_web_plan, test_page_js pass.
