# B1327 tests/test_web_plan.py fails on main

Before (main 075fae6fd): `python3 tests/test_web_plan.py` -> 16 FAILED: "Answer 5..12 sent from the page: runs" got (200, False) want (200, True).

Cause: B1297b's `fold_answers` keeps 4 answers at most per Needs you row, so need_answer5..12 are refused for a 12-option row; the test (F180, written before) still expected all 12 to run. B1297b's own check never ran this suite's row-actions test against the cap. B1249 is not involved in this failure. Obvious: the cap is intended, the test expectation is stale.

Fix: the test derives whether need_answerN fits from `need_answers` of the stand-in row.
After: all checks passed.

**Not verified**: none
