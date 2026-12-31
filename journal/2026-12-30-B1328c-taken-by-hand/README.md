# B1328c: status names a task taken by hand

Before (main): the new test `test_taken_b1328c` in tests/test_status.py failed on main's code:
`TypeError: task_groups() takes from 1 to 4 positional arguments but 5 were given`; and on main `_running_ids`
merged `sched.taken()` into the slot ids, so progress_line said "1 running now" while status_text said
"no task running" and never named the taken task (the iFizBox/B721 report).

Fix: `task_groups` has a `taken` group ("taken by hand"); progress_line passes taken ids apart from slot ids;
`status_text` adds `taken by hand: <ID>  <title>  since HH:MM` (the take worktree's mtime) for each taken task.

After: tests/test_status.py all pass; test_runner, test_ui_model, test_web_status_view pass.

Reopen (after B1334): the fix (8b677603a) is already on main; it was held only by main's red test_runner.
Reran tests/test_status.py and tests/test_runner.py on the current main: both pass. No code change.

**Not verified**: none.
