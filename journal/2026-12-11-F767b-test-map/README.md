# F767b: tests picked by changed files

Added `agent_runner/test_map.py`: `pick(root, changed)` maps changed files to suites (transitive agent_runner imports parsed with ast; page/* and web_page.html to test_web_*; config.py, runner.toml, tests helpers, unknown files or a module no suite reaches pick the full gate; docs/journal/plan pick nothing). `full_gate_due(n, every=10, release)` for the [run] full_gate_every rule.
Tests: tests/test_test_map.py, all pass on this repo.

Decision: config.py and merge.py were not on this task's file line, so the setting and the wiring into the merge are filed as F769.
First try: called _check's check/eq with wrong argument order; fixed.

**Not verified**: the merge does not use it yet (F769), so no live gate timing was measured.
