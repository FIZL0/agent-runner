# B1331 pre-merge check misses suites that import the changed files

Why F856's check missed it: its test only covered main having moved (line cap). When main had NOT moved,
done_premerge returned at once, trusting done's own gate; but with `affected_tests`/`done_test` that gate only
runs the suites of the task's own files, not the importers test_since runs in the merge gate.

Before (main's code): new test `test_importer_suite_caught` in tests/test_done_premerge.py FAILED
("done refuses: the suite of b, which imports a, fails", 3 checks failed).
Fix: when main has not moved and done's gate was narrow and test_since is set, run test_since on the work
itself in a scratch worktree (same path as the merged case, now `_try`).
After: tests/test_done_premerge.py and tests/test_done.py: all checks passed.

Not done here (filed as follow-up): re-check a task on the new main when main moved by more than N commits
while it waited in the queue: that lives in merge code, outside this task's files.

**Not verified**: the whole gate is run by `done`.
