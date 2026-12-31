# T322: F904's skipped check, a real low-memory kill

Ran it: a new test in tests/test_merge_run.py runs a GatePool gate whose command is a memory hog in a
user systemd scope capped at MemoryMax=50M (no swap). The kernel OOM killer kills it (exit 137, a real
kill, not `kill -9` from the script); the pool's F904 path runs the gate once more and the entry passes.
Passed here. The test skips where `systemd-run --user --scope` is unavailable.

No gate_pool.py change was needed.

**Not verified**: a kill by the machine-wide OOM killer during a real merge on the live run (it would
mean starving the shared desktop that other slots run on); the cgroup kill is the same kernel kill path.
