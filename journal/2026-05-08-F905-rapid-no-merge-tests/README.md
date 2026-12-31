# F905: rapid mode merges run no tests

The person picked "No tests on merge in rapid mode, like Paseo".

Did: new `[run] merge_test` (default true); the rapid preset sets it false (a key set by hand wins, like every preset key).
`merge_gate` returns a pass with a log line when it is false. Settings page words and group (checks) added.
Tests: test_config (rapid/normal/by-hand cases), test_settings, test_merge, test_config_settings, test_setting_checks pass.

Decision: `pushes_main` still keys on `[run] test`, so a rapid project with a test command pushes untested merges; that is what the person chose.

**Not verified**: a live rapid-mode run merging a task end to end (covered by unit tests only); full gate left to the merge.
