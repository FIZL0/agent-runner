# T102: a repair session with a real agent in the queue path

Ran F767d1's run path (loop.Run -> merge_run QueueRun -> queue_repair -> merge.repair_merge) with the
real `repair_merge` (not faked), on a scratch repo like tests/test_merge_queue_run.py's `run_project(repair=True)`:
Q1, Q3 fine, Q2 adds a BROKEN file the gate (`python3 check.py`) rejects. Script kept at /tmp/t102/real_repair.py (not committed; one-off, costs usage).

Result (about 15 s of agent time):
- Q2's gate failed; it left the queue, Q3 and Q1 landed meanwhile.
- A real repair session committed on top of the merge: "Q2: repair the merge into main: task/Q2 added the BROKEN file the gate forbids".
- Q2 went back in the queue, passed, and landed last; main has no BROKEN; all merge threads ended.
- "landed as part ... filed Q*a" lines come from the fixture having no done record per task; expected, same in the faked test.

No code change: the check passed.

**Not verified**: the repair handed to the task's own session (fork of TASK_SID); the scratch tasks had no session.

Attempt 4: the earlier two branches did not land only for gate/merge failures outside this task (test_control, a CHANGELOG conflict); brought the journal over unchanged, no re-run (another real session would spend usage again for the same result).
