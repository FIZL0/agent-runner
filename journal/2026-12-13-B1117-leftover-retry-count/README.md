# B1117 leftover retry vs no_commits

Redone fresh on main (wip branches not reused, per the person's note).

- no_commits.stuck skips tasks leftover_retry has a record for (`leftover_retry.retrying`), unless its done passed;
  leftover_retry retries then blocks with its own DECIDE.
- leftover_retry.brief_line uses the branch the retry record saved (wip/<ID> or leftover/<ID>), else newest leftover/<ID>.

Reproduced: new test_with_no_commits in tests/test_leftover_retry.py, run on main's code (a detached worktree of main):
FAILED "retry 1 brief starts from wip/R1", "no_commits does not stop it during the retries",
"not blocked by no_commits after 2 sessions". With the fix: all checks passed.

**Not verified**: a live run with real sessions (the test drives the same calls the loop makes, in its order).
