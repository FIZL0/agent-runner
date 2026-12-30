# T278 test_red_queue robust

The fixer thread (plays the fix landing) had a 200 s wall-clock deadline and ran git rm/commit in the same checkout the runner commits to; under load an index.lock clash raised in the thread (silently killing it) or the deadline passed before the fix task was filed, so main never went green. Now it has no deadline (stops on the event), retries every git step, re-reads TODO.md from main before writing, and records the fix only after the commit lands. Suite passes alone.

**Not verified**: did not reproduce the original load failure (no log of it); the cause is inferred from the code.
