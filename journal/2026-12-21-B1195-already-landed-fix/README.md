# B1195 already-landed fix closes, no Needs you

- Case: a task whose fix landed with another task (opentennis character select) ends its sessions with no commits;
  `no_commits` only ticked when a commit with the task's own id was on main, so after two runs it blocked DECIDE.
- Before (main code + new `test_covered` in tests/test_no_commits_loop.py): `FAIL closed after one run`.
- Fix: `no_commits.covered(said)` reads the session's last words ("already on main", "already landed/fixed",
  "covered by"; not when negated); such a run marks the task done, and the next tick ticks it with
  "Plan: tick X, covered: its fix already on main". A session that adds a test has commits and merges as usual,
  so "lands only the new test" needs no change.
- After: all checks passed.
- Files: changed no_commits.py (where the no-commit handling lives) instead of land.py/merge.py named in the line.

**Not verified**: a real opentennis run (no such session to replay here); the words matching is a heuristic.
