# C105 + T101

C105: tests/test_runner.py no longer imports `runner as R`. A script rewrote `R.name` reads to the module that owns the name (`m_state.C`, `m_loop.finish`...). Sets and `mock.patch.object(R, ..)` go through a small `SH` object in the test that calls `state.share`, so a patch still reaches every module that holds the name (patching only the owner broke ~10 cases, tried first). test_runner.py passes.
T101: ran the real `fence_hook` with agent-lab's config (journal in the plan clone): own journal folder allowed, another task's journal and the main checkout denied.

**Not verified**: other tests (8 files) still import `runner as R` (test_cost, test_lanes_loop, test_merge, test_merge_queue_run, test_no_claude, test_plansync, test_runner_files, test_stack_new_task); the task's files named only test_runner.py. T101 was a simulated hook call, not a live slot session in agent-lab.
