# B1361 merge queue spins

Cause (from run.log 15:26 on): B1296a's gate failed at once in `_prepare` ("conflicts with the stack") though no
stack was left; `_repair_in` saw the same tip and called `hold_for_stack`, which with nothing ahead requeued at
once, silently. Loop every ~2 s.

Before (main's code): tests/test_merge_queue_spin.py FAILED both checks: 4 holds requeued 4 times; the guard
test saw 20 repairs, 'S1: repaired; back in the queue' / 'its gate failed' repeating like run.log.
After: all checks pass; test_merge_queue_run.py and test_merge_queue.py pass.

Fix: hold_for_stack with no stack ahead requeues once, then gives up with the gate output, logged once.
Guard: `_evicted` parks (give_up) an entry evicted 3 times within 10 minutes with the same branch tip, gate
output in its why, logged once.

**Not verified**: a live run with rapid mode on (would need the whole run; the test drives a real QueueRun on a
temp repo instead).
