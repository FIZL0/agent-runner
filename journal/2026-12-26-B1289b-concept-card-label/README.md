# B1289b: concept card in Needs you labelled Concept K4

- A concept's Needs you row has id = its waiting build task (F78) and `concept` = K4; `askChip` (010-plan.logic.js, used by `needTap` for every Needs you card, including `conceptNeedCard` in 070-plan.js) chipped `n.id`.
- Before (main code): new test `test_concept_card_label_b1289b` in tests/test_web_talk.py FAILED: "the card says Concept K4", "not Feature F78, its build task", "one label" — the card rendered `<i>Feature</i> F78`.
- Fix: `askChip` uses `n.concept || n.id`. The card's id (data-needopen) stays F78, so it is still one card per concept and its actions are unchanged.
- After: test_web_talk.py, test_web_plan.py, test_needs_explained.py all pass.
- The fix lives in 010-plan.logic.js, not 070-plan.js named on the task line: that is where the label is drawn.

**Not verified**: a screenshot of the live run page with a real concept waiting (no such item on this run); the node-rendered card HTML is checked instead.
