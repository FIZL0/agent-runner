# T128: run B1145's skipped check, status output with folded asks

Ran it: `status.waiting_text` with 3 tasks blocked on "Log in to Discord Phoenix on this computer" printed
3 separate lines (status never used B1145's fold). Fixed: waiting_text folds with plan_wait.fold_same and adds
"(N tasks)"; shelved still counted. Test added to test_same_ask in tests/test_plan_wait.py. test_plan_wait and
test_status pass. status.py was not on the task's file list, but it is where the check failed.

**Not verified**: none.
