# B1185: gates and landing go on during a usage limit

Cause: `QueueRun._limits` (B1173) paused every gate in the project while any slot was suspended,
and `tick` started no gate, so finished work waited until the reset.

Reproduced: new test `t_gates_run_through_limits` in tests/test_merge_queue_run.py, on main's code:
- FAIL a passing gate lands during the usage limits (got [], want ['L1'])
- FAIL the failing one waits for its repair until the reset

Fix: `_limits` no longer pauses gates (it only resumes a pool left paused) and returns False, so
gates run and land during limits. Runaway gates stay capped by the gate time cap (B1173/F820).
Repair sessions still wait (`GP.wait_limits`, B1175); the conflict fix session in `_repair_in`
(F816) now waits too before it starts. After the fix both checks pass; test_gate_pool's
`t_queue_pause` now checks the gate keeps running under a limit.

**Not verified**: a live run with a real suspended slot (no limit was hit during this session).
