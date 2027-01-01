# B1376: fence Bash writes outside the slot worktree

- Before: new tests/test_tools.py on main's tools.py: 13 FAIL (every denied case, e.g. `git -C <main> apply --index`, `echo > <main>/a.py`, `cp`, `tee`, `sed -i` into main/another slot) passed the fence.
- Fix: tools.fence denies git worktree/index writers (apply, add, checkout, restore, stash, rm, mv, commit, merge, am, cherry-pick, plus switch/revert/rebase/reset/pull) whose dir (cwd, cd, -C) is main or another slot; and redirects/cp/mv/install/tee/sed -i to an absolute path there. Notes folder and own worktree allowed; reads (git log, cat from main) allowed.
- After: tests/test_tools.py all ok; test_no_push, test_shell_rule, test_harness ok.

**Not verified:** test_runner/test_control_harness not run alone (over 120 s); the gate runs them. Relative-path writes after `cd <main>` are not checked (brief asked for absolute paths).
