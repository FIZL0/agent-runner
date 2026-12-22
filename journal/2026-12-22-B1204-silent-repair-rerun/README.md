# B1204: a repair that commits nothing with no FLAKE:/MAIN: line is one gate rerun

- Before (main): new test in tests/test_merge_retry.py failed: `TypeError: repair() got an unexpected keyword argument 'rerun'`
  — on main `merge_retry.repair` always started up to 4 (C109: 2 on the same why) repair sessions after a
  'committed nothing' why, so a prose-ending session cost more sessions instead of a gate rerun.
- Fix: `merge_retry.repair(rerun=True)` (merge_run passes it): the first session's 'committed nothing' (no MAIN:
  answer, checked by `final` first) returns merge.FLAKE with no names, so merge_run requeues for one more gate run.
  Once per task (module set RERUN); a second failure gets the old repair retries.
- After: test_merge_retry passes all checks.
- Changed agent_runner/merge_retry.py + merge_run.py (one kwarg), not merge_queue.py as the brief listed: the
  retry logic lives there.

**Not verified**: a live run's repair count per day (needs a day of real merges).
