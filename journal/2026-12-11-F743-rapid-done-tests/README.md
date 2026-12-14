# F743: rapid mode skips done's tests

- `apply_mode` sets `[run] done_test = "true"` under mode = "rapid" when neither done_test nor affected_tests is set in the files. done then runs a command that passes at once; done.py already treats a done_test pass as partial, so every merge still runs the full `test`.
- Chose a no-op done_test over a new key so done.py (not this task's files) needs no change.
- Tests in test_config.py: rapid sets it, done_test / affected_tests set by hand win, careful leaves it empty. REFERENCE.md mode line and config.py comment updated.
- This repo's own runner.toml is rapid, so its tasks' done now skips the gate; merges still run it.

**Not verified**: a real merge running `test` after a rapid done, end to end (covered by done.py's existing done_test partial path, not run here).
