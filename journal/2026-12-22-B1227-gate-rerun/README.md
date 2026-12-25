# B1227: rerun a merge gate's failed test files alone before a repair

GatePool already could rerun failed tests alone (`failures` regex + `retest`) and pass the gate when they
all pass, but QueueRun never gave it either, so every gate failure went straight to a repair session.
Why B1135's check missed it: tests/test_merge_queue_run.py uses a fake gate whose failure is real (a `bug`
file) and prints no 'FAILED or timed out:' line, so a flake path was never exercised.

Fix: QueueRun passes `flake_marker.GATE_FAILURES` (the 'FAILED or timed out: <file>' lines, or on a gate cut
off at its cap, the last '== <file>' it was in), `retest_cmd` (python3 <file> alone, one at a time, in the same
gate worktree) and `_flake` (appends test/task/time to .runner/flakes.jsonl, logs, hands to the flake list).
All flakes -> pass: the entry keeps its place, no repair. Fails again -> repair with the rerun output in q.out.

Before (main's merge_run.py with the new test): FAIL 'failed once, passed alone: the task lands', FAIL 'no repair
session ran', FAIL 'flake noted', FAIL 'repair gets the rerun output'. After: all ok. merge_queue_run,
gate_pool, release_queue, queue_upstream suites pass.

**Not verified**: GatePool dedups flakes per file for its lifetime (`filed` set, gate_pool.py not in this task's
files), so a second flake of the same file in one run is not written to flakes.jsonl again. Retest only knows
python test files (this repo's gate); another project's gate output gets no rerun (as before).
