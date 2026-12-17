# T158 simulated OOM tests

Default test_plat/test_slot_oom no longer start a memory hog: slot_scope built with probe=False, scope_result faked (success, oom-kill twice). Real kill opt-in with AGENT_RUNNER_REAL_OOM=1.

**Not verified**: the opt-in real path was not run, by the task (never trigger a real OOM while validating).
