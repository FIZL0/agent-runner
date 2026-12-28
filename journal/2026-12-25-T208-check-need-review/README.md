# T208

First pass: installed 0.142.0, blocked until 0.142.3.

Reopened: installed agent-runner is 0.143.1, but the Runner Home process had been running since Dec 22, so it was still on old code and logged "can't open file .../site-packages/run" at 22:43 on Dec 25. I restarted it (`systemctl --user restart agent-runner-home`) at 00:57 and waited 12 minutes, which covered two sweeps (00:57:49 and 01:07:50; SWEEP_EVERY is 600 s).
- journalctl: no "can't open file" lines after the restart. The only sweep error is for a missing /tmp/d15demo project, which has nothing to do with this task.
- need-review.jsonl: no new lines (last write 22:43 Dec 25). Every open card seems to have been reviewed already, so the sweep had nothing new to close or reword.

**Not verified**: new close/rewrite lines from the fixed code path, because no new card came up during the wait. The Needs you count comparison was not done either: there is no "before" count from the old code to compare against.
