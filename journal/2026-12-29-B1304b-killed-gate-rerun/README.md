# B1304b: a killed gate runs again, no repair session

- `merge_retry.repair` now reads the gate log first; when it shows a killed process (signal 9, SIGKILL,
  exit 137, "running low on memory", out of memory / OOM kill) it waits for the run's memory check
  (`gate_pool.memory_ok`, at most 30 min) and returns RERUN_WHY, which `merge_run._queue_repair` already
  takes as "requeue, gate again" with no park (no strike). No repair session starts.
- Test: `test_killed_gate_reruns` in tests/test_merge.py drives `_queue_repair` with the gate output
  "compile command failed due to signal 9".

## Before (main's code, same test minus the new helper's lines, in a temporary worktree of main)
    FAIL no repair session is spent on a killed gate
         got ['B1']
         want []
## After (this branch)
    ok   no repair session is spent on a killed gate
    ok   the gate runs again, and the task is not parked

Tried: first used a new task/B7 branch in the test; the merge then took the conflict path; used the
fixture's task/B1 instead.

**Not verified**: a real gate killed by the kernel OOM killer on a live run (no way to force one safely here);
the unit test covers the decision path.
