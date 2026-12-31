# T315: F889's skipped check, a live merge queue run with a failing stack

Added `t_live_queue_failing_stack_stops_at_first_suite` to tests/test_merge_run.py: a real QueueRun on a temp git
repo with real gate worktrees and the project's own gate loop as `[run] test`; two stacked entries, the second
making suite 2 of 5 fail. Result: the first lands, the second is out with a why naming test_s2, and the suites log
shows no suite after `s2 fail` (only s2's own retest). Passes.

**Not verified**: the run's real queue on this repo's own branches (would need a broken task landing on main);
the test drives the same QueueRun/GatePool code with a real git repo instead.
