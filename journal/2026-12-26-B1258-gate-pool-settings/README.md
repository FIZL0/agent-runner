# B1258 gates_max and before_start never applied to the merge queue

- Before (main code): new tests/test_gate_pool_settings.py failed 6 checks: "gates_max = 2 in a loaded Config gives 2: got 16 want 2"
  (half the cores), "a failing before_start keeps a second gate from starting: got 2 want None".
  Cause: gate_pool read `config.run`, which does not exist; `except Exception` hid the AttributeError.
- Fix: `_run_setting` reads state.C.run (None only when no Config is loaded; other errors raise). A pool made
  without an explicit size reads gates_max again at each start, growing its gate list, and only uses the first N.
- After: all checks pass; test_gate_pool, test_merge_queue, test_merge_queue_run pass too.

**Not verified**: the live run on rycs with gates_max = 6 (not restarted here); the unit check covers the same path.
