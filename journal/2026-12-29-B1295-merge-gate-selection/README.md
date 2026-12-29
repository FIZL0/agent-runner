# B1295 merge-gate test selection for any project

Before (main's code, a detached worktree at main with the new tests copied in):
- tests/test_test_map.py: FAIL Rust test-only change; FAIL a member crate test; FAIL ['tests/test_x.py'] is the full gate
  (a non-agent-runner project's tests/test_x.py was picked and run alone with python3, dropping the rest of `test`).
- tests/test_merge_queue_run.py: TypeError, QueueRun had no settings and `_cmd` never read `[run] test_since`:
  the queue path ignored it (only the old merge.py path honoured it), the regression.

Fix:
- merge_run.QueueRun._cmd honours test_since with {base} = the shared branch tip the stack was built on
  (recorded in _prepare, checked to be a commit); full gate stays every full_gate_every merges, before a
  release, and when no whole gate passed in full_every_hours (clock kept by the queue on a passed whole gate).
- test_map.pick: AgentRunner import map only when agent_runner/ exists; otherwise `_pick_other`: docs pick
  nothing, Cargo integration test files of one crate become cargo entries, anything else is the whole gate.
- run_gate_cmd narrows only the single bare `cargo test` in `test`; fmt/clippy/other steps run unchanged.
- The project-independent selector is test_since (any command); documented in REFERENCE "Merge queue".

After: all three suites pass.

**Not verified**: on OpenScrap's real runner (not to be edited); the full_every_hours clock resets per run
(first merge after a restart is whole), by design, conservative.
