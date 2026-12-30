# B1297b: buttons for items filed without options, folded repeats

- Before (main's ui_model_need.py, new test): `FAIL B808 gets Yes (recommended) / No` -- B808 showed no buttons.
- After: tests/test_ui_model_need.py all checks passed (B808 Yes/No, B803a folded to 4, open question none).
- Fix: wrappers at the end of ui_model_need.py: need_answers adds Yes/No to plain yes-or-no DECIDEs,
  folds repeats and Drop, caps at 4 (keeps the recommended); needs_rows strips run notes from the shown
  question, keeping the filed words in `what_filed` (option tasks key by it). Button values stay the filed words.

**Not verified**: the run page look by screenshot (model-only change; the page draws `answers` as before).
