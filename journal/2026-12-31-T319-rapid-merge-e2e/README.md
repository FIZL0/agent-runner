# T319: rapid-mode merge end to end

Wrote tests/test_rapid_merge_e2e.py: a throwaway repo with `test = "false"`, a task branch, real `merge.merge`.
First run FAILED in rapid mode: the merge queue (merge_run.run_gate_cmd) ran `[run] test` anyway; F905 only
skipped it in `merge_gate` (the old path). Fixed: run_gate_cmd returns `true` when merge_test is false.
Now rapid lands F1 despite the failing test; normal keeps it off main. test_merge_run, test_merge_queue_run pass.

**Not verified**: a merge by a real running runner with a live agent session (the test stands the session in by
hand-made branch, as test_lanes_e2e does); full gate left to the merge.
