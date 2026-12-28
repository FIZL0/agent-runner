# F852: cap merge-queue test runs at once

- `merge_run.test_runs_cap(cpus, load, setting)`: `[run] test_runs` when > 0, else min(cores/4, idle cores/4), at least 1.
- `QueueRun(test_runs=...)` wraps can_start with that cap; the run's queue (`queue_for`) uses it. The pool's size (gates_max) stays the upper bound.
- An entry the cap holds back shows "Waits for a free test run" (state `wait`, ui_model_mqueue).
- Test: t_test_runs_cap in tests/test_merge_queue_run.py (unit cap values; a queue of 6, pool of 6, cap 2: peak 2). Passed.
- Decision: the cap only applies to the run's queue; bare QueueRun in tests keeps the old behaviour so other tests' peaks stay.

**Not verified**: the effect on a real loaded run (timing tests no longer starving) — needs a live busy run; not done here.
