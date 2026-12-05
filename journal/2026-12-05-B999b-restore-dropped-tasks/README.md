# B999b: restore tasks a merge dropped from TODO.md

Next: none.

- Reproduced in tests/test_plan_guard.py `t_dropped_restored`: a branch whose TODO.md lost B2, merged with git, leaves B2 in neither TODO.md nor DONE.md (asserted before the restore). On main the test fails (no `restore_dropped`).
- Fix: `plan_guard.restore_dropped(d, base, todo, done)` appends each task (with its note lines) from base's TODO.md that is in neither file, and logs `restored ID dropped by task/X` (X from the merge whose result first lacks it). merge.py calls it at the start of `carry_notes`, which both the merge-ahead build and `batch_build` run before archiving; merge.py stays at its 1500-line cap (docstring shortened).
- First test layout produced a conflict instead of a drop; spaced the lines so git merges cleanly and drops the line.

**Not verified**: a real run's merge in the loop (covered only by the unit test and existing merge suites); plan_external runs are skipped, as for carry_notes.
