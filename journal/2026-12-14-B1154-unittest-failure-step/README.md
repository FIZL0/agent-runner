# B1154: unittest gate failure read as merge

Before (main): `T.step_of('parked','gate failed: FAILED (failures=1)')` gave `merge`, next `retry and fix what stopped it`;
the new test_words checks failed on main ("3 FAILED", two of them B1154's).
Obvious fix: STEPS' tests words had only 'test'; added unittest's `FAILED (failures` / `FAILED (errors` and `AssertionError`.
After: tests/test_tried_why.py passes.

**Not verified**: none.
