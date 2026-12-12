# F767g: docs for the merge queue

- REFERENCE.md: new `### The merge queue` section (order, parallel gates, landing, flakes, picked tests, full_gate_every, gates_max, no holds); `gates_max` and `full_gate_every` in the runner.toml block.
- config.py: added `[run] gates_max` (0 = half the cores) and `full_gate_every` (10) to DEFAULTS, as gate_pool.py's docstring said F767g would; without them the D3 check would call the doc keys extra.
- GLOSSARY: "Merge queue" already names GitHub's queue (PR mode), so the run's one is "Run merge queue".
- D3 check run alone: passes (0 FAIL).

**Not verified**: the full tests/test_runner.py in this slot fails in the failed-gate block (`done` gate tests: FileNotFoundError on .git/worktrees/s1/agent-runner/failed-gates/T2) before reaching D3; that code is untouched here (looks environmental: the slot's own worktree name s1/s2), left for the merge gate.
