# F935: refuse a slot session's staging in the main checkout

git has no hook for `git add`, so the session-level guard goes in the git fence (tools.fence, asked before
every tool call): a slot session's `git add/stage/commit/rm/mv/apply/am/merge/cherry-pick/revert/stash` run in
the main checkout (cwd, `cd DIR`, or `git -C DIR`) is denied. Edit/Write there was already denied. Sessions
without a worktree (control sessions in the main checkout) are untouched. Tests: tests/test_main_fence.py.
Changed tools.py, not gitops.py (the brief's file): the fence is where session tool calls are checked.

Live check of F934's hook: F934 is merged, but the main checkout has no .git/hooks/pre-commit yet; it is
installed at the first task push by a runner running the new code (the running runner may predate the merge).

**Not verified**: the fence in a live session (unit-tested only); F934's hook after a live push, for the reason above.
