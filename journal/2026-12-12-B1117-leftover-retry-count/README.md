# B1117 leftover retry vs no_commits

- Reproduced: new test_with_no_commits in tests/test_leftover_retry.py failed on main ("retry 1 brief starts from wip/R2", "session 2: no_commits does not block during retries").
- Fix: no_commits.stuck skips tasks leftover_retry holds a record for (leftover_retry.retrying); after the last retry leftover_retry's own DECIDE blocks it. brief_line uses the recorded saved branch (wip/<ID> too), then leftover/<ID>*, then wip/<ID>.
- After: test passes; test_no_commits_loop, test_pr_feedback pass.

**Not verified**: a live run with real sessions (the test drives the modules directly); full gate runs at merge.

## Second attempt
wip/B1117 failed to merge (conflict in plan/CHANGELOG files, not code). Re-applied its code and test on fresh main. Reproduced: new test fails on main code (2 FAILED: brief wip line, no_commits blocks), passes with fix.

**Not verified**: live run with [run] retries = 2; covered by the test only.

## Third attempt
Earlier two parked on merge conflicts (CHANGELOG/plan files). Brought only code, test and journal from wip/B1117-2 onto fresh main. Test alone on main code: 2 FAILED (brief line, no_commits block); with fix: all pass.

**Not verified**: none

## Fourth attempt
wip/B1117-3 conflicted only in CHANGELOG.md. Brought code, test, journal onto fresh main (no CHANGELOG/plan edits by hand). Test on main code: 2 FAILED; with fix: all pass.

**Not verified**: a live run with [run] retries = 2 (test drives the modules directly).
