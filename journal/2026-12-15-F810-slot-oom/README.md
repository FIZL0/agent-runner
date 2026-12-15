# F810 slot OOM wiring

B1161a landed (plat.slot_scope/scope_result/oom_reason). The old wip/F810 only held stale reverts of other tasks; not used.

Did:
- `[run] slot_memory_share` (0.5) in config.py, with settings-page words.
- New `agent_runner/slot_oom.py`: `scoped` wraps a slot's agent argv in a systemd user scope capped at that share (unit name kept in notes/slotN.scope); `ended` reads scope_result at the slot's end, counts kills in notes/<ID>.oom, and says resume or (2nd kill) block; `block` blocks the task with DECIDE and the peak, committed like block_parked.
- slots.py HiddenMux.open wraps argv (not on Windows); loop.py reap logs 'killed for memory (peak N MB)', queues a resume, or blocks. loop.py was not in the task's files but is where a slot's end is handled.
- tests/test_slot_oom.py runs a real Python memory hog under a 96 MB scope twice: killed, run goes on, first resumes, second blocks, TODO gets the peak.

**Not verified**: a whole run loop with a real agent killed for memory (the test drives slot_oom directly, not loop.reap); the stream (headless) path with the scope prefix was not started for real.

Reopened (after the merge gate failed): brought slot_oom and its wiring over from wip/F810-2 (only F810's own
files; its other diffs were stale reverts of main). tests/test_plat.py failed "the other slot goes on" because
the hog, throttled by MemoryHigh, took ~57 s to be killed while the calm slot slept only 30 s: the calm slot now
sleeps 900 s (killed in finally) and the hog gets 300 s. tests/test_tools_page.py passed here as it is.
Review fix: a block that cannot be written now (plan busy) resumes the task; its next kill tries the block again.
