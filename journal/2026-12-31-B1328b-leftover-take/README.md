# B1328b: the run releases a leftover take worktree

- Before (main's code): new test_leftover_take in tests/test_sched.py FAILED:
  "the leftover T1 is no claim" got {'T1','T2','T3','T4','T5'}; "its worktree is removed" got True; choose gave None.
- Fix: sched.taken() drops and `git worktree remove`s a take-<ID> worktree that is detached, clean, has no
  commits no branch/tag holds, has no task/<ID> branch, no pending halt request (take_back waiting), and is
  over 60 s old (take_back makes the worktree a moment before it writes its halt request). Logs one line.
- After: same test passes; T2 (edits), T3 (own commit), T4 (halt pending), T5 (task branch) kept.
- test_cmds.py passes too.

**Not verified**: the full gate (runs at merge); a live run with a real leftover.
