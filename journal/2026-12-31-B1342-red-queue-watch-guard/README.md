# B1342: test_red_queue on main; memory_watch crash with C None

- tests/test_red_queue.py: run on main (382d2f12a) in this worktree: all checks pass, incl. 'nothing parked' and 'both landed once the fix was in'. T283 (fixer waits for both entries held) fixed it before this task started; no change made.
- watch_guard.memory_watch: obvious bug: it read `C.run[...]` outside any try, with `C` imported by name from state (None until init, and stays None in this module if imported before init). Before the fix, new tests/test_watch_guard.py fails on main's code: `FAIL memory_watch crashed with no config: AttributeError("'NoneType' object has no attribute 'run'")`. After: passes. Fix reads `state.C` at call time and skips the look with no config.

**Not verified**: none.
