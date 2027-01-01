# B1358: a killed batch gate runs the same batch again

Why R220's check (really B1304b's test_killed_gate_reruns) missed it: it tested only
merge_run._queue_repair, the path after merge_batch has already given up on one task. In a batch,
batch_test saw the killed gate's why first and went to blame / merge_fixable.red_out, which split the
batch and sent members out (ALONE) before any kill check ran.

Before (main code): new test_killed_batch_stays in tests/test_merge.py FAILED 4 checks: the gate ran once,
blame was called, R2 went into ALONE, batch_test returned the kill's why.
Fix: merge_retry.gate_unkilled waits for memory (wait_memory) before each gate run, and reruns the same
batch (up to 3 runs) while merge-gate.log shows a kill; batch_test calls it (merge.py stays at 1500 lines).
After: tests/test_merge.py all checks passed.

**Not verified**: a real OOM kill on the live run (counted only via the unit test with a fake gate).

Reopened after B1365 landed: fix already on main (cfc2930b8); tests/test_merge.py passes again on current main.
