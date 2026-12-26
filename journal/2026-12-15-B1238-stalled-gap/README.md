# B1238 Stalled pill in the handoff gap

- Before: added `test_gap_starting` to tests/test_ui_stalled.py; on main's code it FAILED: "a short gap says Starting…" (pill said Stalled 5s into the gap).
- Fix: `idle_for` in ui_model_snapshot.py keeps when the idle gap began (per run, keyed by its STATE path, in the process), `run_say` says 'Starting…' (ok) until STALL_AFTER=60s, then 'Stalled'.
- After: test_ui_stalled.py all pass (5s → Starting…, 75s → Stalled); test_stalled_says_why now opens the gap 120s back.
- Note: the since-time lives in the serving process; a fresh one-shot snapshot (CLI) starts the gap at its own call, so says Starting… once.

**Not verified**: none beyond the above (no screenshot; the pill text comes straight from run_say).
