# B1142 A skipped check gets one follow-up at most

- Why B1016's check missed it: tests/test_task_outcome.py checked each case once (one task skipping one check
  files one Run the check task) but never the chain: the Run the check task itself skipping the same check again.
  outcome_triage.settle / settle_hand filed a new task for any skip, whatever task skipped it.
- Fix: outcome.is_follow_up(c, tid) reads the task's plan line; a "Run the check(s) X ... skipped" or "Next try at"
  task's skipped checks go on the Try these by hand list, and it files no further next try.
- Before (main code, test present): `python3 tests/test_outcome_route.py` -> FAIL the follow-up skipping again files no further task; FAIL the check is on the by-hand list.
- After: all checks passed.
- Slip: I edited via a python heredoc and ran `git stash` once (popped back right away, nothing lost) against the rules.

**Not verified**: the lumen chain on its real plan (other machine's runner); covered by the unit test only.
