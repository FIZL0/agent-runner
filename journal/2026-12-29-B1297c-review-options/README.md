# B1297c: Needs-you review never keeps a DECIDE without options

- Added two tests to tests/test_need_review.py with iFizBox B808's real text and a stub model.
- Before the fix, on main's need_review.py: `python3 tests/test_need_review.py` -> `FAIL asked once more` and
  `IndexError: list index out of range` (the keep verdict for B808 was taken at once, no second ask).
- Fix: `refusal()` refuses a keep (or a rewrite with not 2-4 options) for a DECIDE/question with no options, unless
  the model marks it `"open": true`, and refuses options that mean the same (`option_key`: lowercase words minus
  filler like it/the). The model is asked once more with the reason; the second answer is taken, same options folded.
- After: all checks passed.
- Slip: I first wrote the test in the main checkout by mistake; copied it to the worktree and restored main's file.

**Not verified**: a live run with the real model (Haiku) — tests use a stub, as the task's Check asks.
