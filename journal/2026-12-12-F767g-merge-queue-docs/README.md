# F767g: docs for the merge queue

- Reapplied the earlier attempt (wip/F767g) onto current main: REFERENCE.md `### The merge queue` section (order, parallel gates, landing, flakes, picked tests, full_gate_every, gates_max, no holds); `gates_max` and `full_gate_every` in the runner.toml block.
- config.py: main already had `full_gate_every`; added only `[run] gates_max` (0 = half the cores), as gate_pool.py's docstring said F767g would; without it D3 would call the doc key extra.
- GLOSSARY: "Merge queue" already names GitHub's queue (PR mode), so the run's one is "Run merge queue".
- D3 check run alone: 0 FAIL.

**Not verified**: the whole tests/test_runner.py in this slot fails in the failed-gate block (FileNotFoundError on .git/worktrees/s1/agent-runner/failed-gates/T2), as on the earlier attempt; code untouched here, looks environmental (slot worktree name); left for the merge gate.

Retry 4: applied wip/F767g-3 docs/config/glossary diff onto current main (no plan/CHANGELOG edits, which caused the conflict). tests/test_runner.py passes.

**Not verified**: none
