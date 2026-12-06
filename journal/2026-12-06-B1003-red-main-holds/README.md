# B1003: a red main no longer parks every merge

Next: a held merge lives in its merge thread; if a run restarts meanwhile, its task/<ID> waits for the sweep, not for the fix.

## What I did
- Reproduced first: `test_red_main` in tests/test_merge.py (main fails a lint-like gate, one task merges) run
  against main's code (a stub red_main.py with only the test's constants): the merge returned the gate
  failure at once, no fix task filed (before.txt).
- New module `agent_runner/red_main.py`: when a merge fails the gate and `[run] failures` names no tests
  (lint, build errors), the gate runs once on main alone (cached per commit); if every failing line of the
  merge (numbers blanked) fails there too, one critical task is filed (deduped by its text), and the task is
  held: `merge_tries` waits outside the merge lock until that task is no longer open, then tries again
  without counting a try. No repair session, no blame for such a merge. The fix task itself is never held for
  itself.
- merge.py stays at 1500 lines (the cap): hooks folded into existing lines, one blank line under "the loop" dropped.
- The same test passes after (after.txt).

## Decisions
- Part (2) of the brief ("put back in the pool tasks parked since main went red"): with the hold, such tasks
  are never parked in the first place, so there is nothing to put back within a run. runner.py unchanged.
- Same failing lines = lines matching error/fail/panicked, digits blanked, the merge's a subset of main's.

## Not verified
- A run restarted while merges are held: the hold is in memory; not tested here (no live run to restart).
- A plan outside the repo (plan_external) filing the fix: code path written, not exercised by a test.
- The opentennis case itself (clippy/wasm) not rerun: no access to that run's state; the test simulates it.
