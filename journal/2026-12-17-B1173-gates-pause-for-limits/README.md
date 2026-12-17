# B1173: merge queue gates pause for the usage limits, and every gate has a time cap

Reported: 'Merge queue #1 · gate running 1105 min' after the run paused at the usage limits.

## Reproduce (before the fix)
New checks in tests/test_gate_pool.py (t_limit_pause, t_queue_pause), run on the main branch's code:
`python3 tests/test_gate_pool.py` failed: `AttributeError: 'GatePool' object has no attribute 'pause'` —
the pool had no way to stop gates for the limits, and its `timeout` defaulted to None (no cap at all), so a hung
gate ran for ever and the run page counted its minutes up. After the fix: all checks pass.

## What changed
- gate_pool.py: `GatePool.pause(why)` stops running gates (result 'paused', the gate worktree keeps its merge),
  starts none while paused; `resume()` gives back the paused entries once. `gate_cap()`: every pool gets a time cap,
  `[run] gate_max_minutes` (read with `.get`, default 90). `limits_paused()`: true while a slot's
  `<tid>.suspended` mark (B904's usage-limit suspension) is still in the future.
- merge_run.py: `QueueRun(limits=...)`; each tick pauses the pool while limits hold, and on lifting puts the
  paused entries back to start their gate again. `state()` marks paused entries `paused: True`, `since: None`.
- ui_model_mqueue.py: such a row reads 'Gate paused for limits'.

## Decisions
- "Paused for limits" = some slot is suspended at the provider usage limit (B904 marks), not the % caps
  (`capped()`): the caps only hold new tasks, and running work still finishes and merges by design.
- `gate_max_minutes` not added to config.py's defaults (not in this task's files; `.get` with a default works).
- Paused gates are restarted from scratch (the merge is rebuilt by `prepare`); kept worktree keeps builds warm.

## Not verified
- Repair sessions are not paused by this change: they are agent sessions that hit the limit themselves; stopping
  them mid-repair needs the merge_retry path, outside this task's files. Not filed as a separate task yet (see --next).
- The live run page with a real limit pause: not run (would need a real usage limit); the words are checked
  through ui_model_mqueue in the test.
