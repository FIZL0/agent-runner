# B1330 merge queue: one failure resets the whole stack

- Before (main's merge_queue.py, the new test in tests/test_merge_queue.py run against it): FAIL "at most depth entries gated at once", FAIL "at most depth entries re-gate", FAIL "a disjoint entry keeps its pass", FAIL "the disjoint entry lands without a new gate".
- Fix: `MergeQueue.depth` caps the window of unheld entries gated at once (merge_run sets it to the gate pool's size, at least 2); `_keep_passes` keeps a passed entry's pass when the evicted entry's files, the suites it ran and failed do not overlap the suites the entry behind ran (merge_run records them in `_cmd`; whole runs and test_since runs count as unknown = overlap everything).
- After: all checks pass; tests/test_merge_run.py passes.
- Decision: a DOUBT entry still re-gates (its own gate failed; settling it to passed without a run on the new stack is not sound). Only PASSED entries keep their pass.

**Not verified**: a live run with many failures (no such load here); the failed suites are not passed from merge_run yet (the suites the failed entry ran cover them, conservative).
