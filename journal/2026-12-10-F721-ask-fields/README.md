# F721: an ask's steps and device come from its fields

- need_detail.detail(): `where` is only the ask file's `where`; `steps` only the ask file's `steps` (or an old wizard
  script's, which are fields too). The `place()` word guess (PLACE regex) is removed. The pieces the agent's words used
  to be split into as steps now show as written, in `lead`, never numbered. No fallback for old asks, as asked.
- `done --blocked` has no --device/--step flags; the ask file is the field route, so asks.py needed no change.
- Tests: new tests/test_need_detail.py (fields used; nothing guessed). Updated old expectations in
  test_need_blocked.py (helper now checks steps are empty and reads the lead) and test_ui_model_need.py.

**Not verified**: the look of a Needs you card with lead-only text on a phone (no screenshot taken; the page code is
unchanged, it already shows a lead).
