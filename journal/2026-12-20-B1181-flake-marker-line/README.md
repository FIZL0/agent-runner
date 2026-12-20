# B1181 (with F819): flake filing reads prose

- New `agent_runner/flake_marker.py`: `marker_line` (only list/bold marks before `FLAKE:`/`MAIN:`, and no other marker or `/` after it) and `plausible_name` (at most three words outside quotes, no closing full stop). Used by `merge.flake_said`, `merge.flake_names` and `red_queue.mains_own_said`.
- Test `test_flake_marker_line` in tests/test_merge.py, with both bullet forms (the exact fixer.log line with backticks too).
- Before, on main's code (main worktree + new test): `FAIL prose is no FLAKE line ... got ["/ MAIN::** I'm giving neither", "because no test failed and main isn't broken."]`, and `FAIL a sentence is never a test name`. After: all pass; test_runner.py (real-marker tests) passes.
- Tried: helpers in merge.py first; that put it at 1510 lines and broke test_runner's 1500-line module check, so they moved to their own module.
- mains_own_said already gave None for the bullet on main (`\W*` cannot skip "FLAKE"); now it uses the same strict marker rule.

**Not verified**: none.
