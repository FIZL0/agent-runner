# F767c gate pool

Added agent_runner/gate_pool.py: GatePool runs up to gates_max gates (C.run.get('gates_max'), default cores/2)
in kept worktrees gate1..N; a gate beyond the first starts only while `can_start` (default: [run] before_start
passes). Cancel kills the gate's process group. A failing test (by a `failures` regex) is rerun alone with
`retest`; a pass there is a flake: the entry passes, the flake is filed once (default: land.flaky).
Commands are callables, so the merge queue wires them later (not in this task: merge.py not on its files).

tests/test_gate_pool.py: side by side, memory hold, cancel, flake filed once, real failure.

**Not verified**: wiring into the merge queue (out of this task's files); real `git worktree add` path is not
exercised by the test (repo=None path used).
