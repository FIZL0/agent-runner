# F889 merge gate fails fast

Found: `[run] test` and tools/test_since.py already stopped at the first failing suite; the run's narrowed
gate used `set -e`. What was missing: none of the narrowed/test_since gates named the failing suite in the
`FAILED or timed out: tests/x.py` form the gate pool reads, so the repair could not say which suite failed.

Did: run_gate_cmd's narrowed command now stops at the first failure and prints that line; test_since prints it too.
Test: tests/test_merge_run.py t_gate_stops_at_first_failing_suite (5 suites, suite 2 fails: 3-5 never run, suite 2 named).

**Not verified**: a live merge queue run with a failing stack (needs a real failing merge); covered by the unit check.

Gate after merging main: tests/test_red_queue.py fails on main itself (checked in a detached main worktree); filed B1348 (critical). Blocked --after B1348.
