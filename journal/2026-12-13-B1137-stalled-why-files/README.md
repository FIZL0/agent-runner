# B1137: Stalled card says why for reasons other than tried tasks

- Reproduced on main's code: new case `test_stalled_by_files` in tests/test_ui_stalled.py (idle run, F1 taken by
  hand holds a.py, ready T7 names a.py). Before the fix it FAILED: pill says Stalled, but `snap['stalled']` was `{}`
  ("the waiting task named: got None, want ['T7']"; "the reason: {}"). After: passes, words
  "Nothing can start now: T7 waits for files: a.py held by F1."
- Fix: `retry_tried.stalled_why` falls back to `sched_why`, which reads the scheduler's dry run
  (status._cached_why → sched.explain) for each ready task; no Retry control for those (only tried tasks get one).
- First try of the test failed for a test reason: the scheduler reads the plan off the branch, so the edited
  TODO.md must be committed in the fixture.
- Why B990's check missed it: B990 fixed one cause of an idle run (a CONFIRM's whole-dir glob holding B tasks) in
  sched; its check tested the scheduler only, never that the run page says why a run is idle. This gap is the page
  side, which B1136 covered only for tried tasks.

**Not verified**
- Pressing "Retry them" on a live run stalled by tried tasks (B1136's skipped check): needs a live run stalled that
  way; this worktree has no such run, and making one would mean failing real tasks on the person's runner.
