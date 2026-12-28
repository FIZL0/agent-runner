# B1255: tests/test_runner.py "fails on main" (8f466b6da8)

- `python3 tests/test_runner.py` on main (d4752decd, which holds B1254's 8f466b6da): rc=0, all checks pass. So main is not red.
- Why it was filed: F861's gate failed at 05:10 (before B1254 landed) with B1254's failures (pressure_limit, runner.py line cap; merge-gate.log). Its "does main fail on its own" check (`red_queue.check`) ran on the old tip; B1254 landed at 06:16:44 while it ran, so B1254 was no longer open and `file_fix` filed a new fix naming the *new* tip 8f466b6da. B1254's check did not miss anything: its fix was right; the runner's stale verdict filed B1255.
- Before (main code): new test `t_branch_moved_during_check` in tests/test_red_queue.py FAILED: "nothing held: got 'B1' want ''" and a fix filed against the new tip.
- Fix: `red_queue.check` checks again when the branch moved during the check (up to 3 times). After: tests/test_red_queue.py all checks passed.

**Not verified**: the `said_mains_own` path (a repair session saying main's own) has the same kind of staleness but no worktree to recheck in; left as is.
