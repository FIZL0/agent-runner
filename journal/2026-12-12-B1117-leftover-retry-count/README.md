# B1117 leftover retry vs no_commits

- Reproduced: new test_with_no_commits in tests/test_leftover_retry.py failed on main ("retry 1 brief starts from wip/R2", "session 2: no_commits does not block during retries").
- Fix: no_commits.stuck skips tasks leftover_retry holds a record for (leftover_retry.retrying); after the last retry leftover_retry's own DECIDE blocks it. brief_line uses the recorded saved branch (wip/<ID> too), then leftover/<ID>*, then wip/<ID>.
- After: test passes; test_no_commits_loop, test_pr_feedback pass.

**Not verified**: a live run with real sessions (the test drives the modules directly); full gate runs at merge.
