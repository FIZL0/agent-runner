# B1339: done on a taken task committed only the tick

Cause found in history: R212's done commit (618027dfb) and R214's (30bc73c58) sit on main's first-parent line,
not on task/R212: `done` ran in the main checkout, not in the take worktree. So it ticked and committed the plan
and CHANGELOG on main, while docs/research/*.md stayed uncommitted in ~/runs/.../take-R212, and `take --merge`
refused for those uncommitted edits. `git add -A` itself was fine.

Before (main's code): new test `test_taken_elsewhere_b1339` in tests/test_done.py failed:
`FAIL done in the main checkout refuses`, `FAIL nothing committed on main` (HEAD moved a8a79ce != eb9617f).

Fix: `done.held_elsewhere`: when another worktree has task/<ID> checked out and this checkout is on another
branch, done refuses (exit 2) naming that worktree; nothing ticked or committed.
After: the same test passes, and done run in the take worktree commits the docs/research file.

**Not verified**: none.
