# B1175: merge-queue repair sessions wait out the usage-limit pause

B1173 paused the merge queue's gates during a usage-limit pause, but the repair path (merge_run._repair_in ->
merge_retry.repair) still started repair sessions mid-pause; those stall, and the entry shows "gate running"
for hours. B1173's check only covered the gate pool, not the repair thread.

- Before: new check in tests/test_merge_retry.py (repair must not call repair_merge while paused) failed on
  main's code: `TypeError: repair() got an unexpected keyword argument 'hold'` (main has no way to hold).
- Fix: `merge_retry.repair(..., hold=)` called before each repair session; merge_run passes
  `gate_pool.wait_limits(q.limits)`, which polls every 30 s while the limits pause the run.
- After: test_merge_retry and test_gate_pool (new t_repair_waits) pass.

**Not verified**: the live run page during a real usage-limit pause: needs a real limit hit, which this
session cannot cause on demand.
