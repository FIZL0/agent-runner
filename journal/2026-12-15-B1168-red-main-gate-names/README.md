# B1168: red-main check reruns only the gate's failing suites

- Cause: with `[run] failures`/`retest` unset, `red_queue.fails_on_branch` reran the whole gate on main and
  compared failing lines; a suite's failure lines vary run to run (temp paths), so they were rarely a subset.
- Before (main's code): new test `t_gate_names_no_retest` in tests/test_red_queue.py (gate loop like this repo's,
  tests/test_x.py fails on main with a varying temp path line, no failures/retest) FAILED on main:
  "3 FAILED: one fix task filed for tests/test_x.py / nothing parked / both landed once the fix was in".
- Fix: `red_queue.gate_names` reads 'FAILED or timed out: X' (regex now shared as `park_why.GATE_FAILED`) and
  `rerun_alone` runs each named `.py` suite alone on main; red when all fail there too. Non-.py names keep the old
  whole-gate path.
- After: the same suite passes (all checks passed); the old two tests still pass.

**Not verified**: none (the gate runs on merge).
