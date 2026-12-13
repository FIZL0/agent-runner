# B1117 leftover retry vs no_commits

Redone fresh on main (wip branches not reused, as asked).

- Before: new test `test_with_no_commits` in tests/test_leftover_retry.py failed on main's code with 6 FAILED:
  "retry 1 brief starts from the saved wip branch", "no_commits leaves the retries to leftover_retry",
  "session 3: no retry", "leftover_retry's own DECIDE" etc. (no_commits blocked after session 2; brief_line saw only leftover/).
- Fix: no_commits.stuck skips tasks leftover_retry.pending() holds; leftover_retry forgets a task whose run saved
  nothing (so no_commits counts again); brief_line also takes wip/<ID>(-N), preferring the recorded save.
- After: test_leftover_retry all checks passed; test_no_commits_loop and test_pr_feedback pass.

**Not verified**: not run live in a real run with retries = 2 (the test drives the same functions the loop calls).
