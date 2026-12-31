# B1313: safeguards refusal not caught

- Before (main code): new test_safeguards_refusal in tests/test_no_commits.py FAILED on main:
  "api_error spots the safeguards wording" and "not resumed: the session ends" (watch.cut_off treated the
  safeguards message as a cut-off, so the session was resumed again and again: the hours-long Working slot).
- Fix: `_API_ERR` in no_commits.py also matches `API Error: ... safeguards flagged` / `violate our Usage Policy`.
  Now cut_off returns None (no resume), the loop's api_error path counts it as a no-commit run (the next run is a
  fresh session, on the fallback model by the existing retry path) and blocks under Needs you with the API's words.
- After: the whole suite passes.
- loop_reap.py needed no change: the loop path already routes through no_commits.api_error.

**Not verified**: the real 958-minute session from the other project (its transcript is not here); checked with a
transcript built in the test.
