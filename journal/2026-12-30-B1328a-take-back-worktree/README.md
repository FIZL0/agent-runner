# B1328a: take_back always removes its take worktree

- Added test `test_take_back_interrupted_b1328a` (tests/test_cmds.py): interrupts take_back (KeyboardInterrupt during the halt request) and makes the first removal fail.
- Before the fix, on main's code, it failed: `2 FAILED: interrupt: no take worktree left; removal fails once: no take worktree left`.
- Fix (agent_runner/cmds.py): the wait runs in try/finally; any way out that did not take the task removes the worktree via new `drop_take_worktree` (retried removal, then rmtree + `git worktree prune`).
- After: `all checks passed`.

**Not verified**: the real iFizBox B721 interrupt by hand (a live run + Ctrl-C); covered by the mocked test only.
