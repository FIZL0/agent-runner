# F904: merge gate reruns failed suites once before blaming a task

The pool already reran each named failing suite alone (B1227). Two gaps, fixed in `gate_pool._judge`:
- Since F889 a gate stops at its first failing suite, so when that suite passed alone the entry passed with the
  later suites never run. Now the whole gate runs once more; only suites failing there that were not already
  flakes count (or the original names when none is named).
- A gate killed whole by SIGKILL (low-memory kill; rc -9, or 137 through the reaper's shell) with no suite named
  now runs once more before it fails.

Tried: matching rc < 0 for a kill; the reaper wrapper reports 128+sig, so 137 is matched too.

Tests: new `t_gate_reruns_failed_suite_then_whole_gate` in tests/test_merge_run.py; test_gate_pool.py still passes.

**Not verified**: a real low-memory kill on a live run (simulated with `kill -9 $$`).
