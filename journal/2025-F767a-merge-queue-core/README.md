# F767a merge queue core

Added agent_runner/merge_queue.py (pure logic) and tests/test_merge_queue.py; all checks pass.
Decision: an urgent entry never goes ahead of one already testing/passed (keeps their gates).

**Not verified**: none (not wired into the run yet; that is later work).
