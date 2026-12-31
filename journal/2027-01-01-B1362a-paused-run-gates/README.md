# B1362a: a paused run ends its gates

- Before (main's gate_pool.py): `python3 tests/test_rest_gates.py` failed 6 checks: "the pause ends the running gate (got None)", "no gate starts while the run is paused (got 2)", "a repair waits while the run is paused", "the stopped gate is given back on resume". The usage-held checks passed already (B1185).
- Fix in agent_runner/gate_pool.py: `run_paused()` (state.PAUSED, not forced); `start` refuses and pauses the pool while the run is paused; a watcher thread per pool ends running gates within a second of the pause (pool.pause: SIGTERM, then SIGCONT so a frozen gate takes it); `wait_limits` also waits while paused, so no repair starts. On resume merge_run's `_limits` already gives the paused entries back to the waiting list, and `start` runs them.
- After: tests/test_rest_gates.py, test_gate_pool*, test_merge_run all pass.
- Premerge (done_premerge.py) is outside this task's files; it runs in the session's own done, which the pause freezes.

**Not verified**: the real iFizBox run on omarchy-desktop (a live paused run with a long Rust gate); covered by the test with a fake gate.
