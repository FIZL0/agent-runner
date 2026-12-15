# B1161a: contain OOM to one slot

- Before (main): `python3 tests/test_plat.py` failed: AttributeError: module 'agent_runner.plat' has no attribute 'slot_memory_max' (no slot scope existed, so a hog had nothing containing it).
- Added in plat.py: slot_memory_max (share of RAM), slot_scope (systemd-run --user --scope with MemoryMax/MemoryHigh/MemorySwapMax=0, slot raises its own oom_score_adj to 500 since unprivileged can't lower the run's), scope_result (Result + MemoryPeak, then reset-failed), oom_reason.
- After: test runs a python memory hog in a 64 MB scope: Result=oom-kill, peak 64 MB; a second slot scope and the test process (the run) go on. All checks ok.
- Wiring into the slot start, the setting, resume and block-after-2 live in slots/runner/config (not this task's files): filed F810.

**Not verified**: the end-to-end resume/block of a task after OOM (F810 does it). Scope OOMScoreAdjust property is not used (scopes take no exec properties); slot raises its own score instead.
