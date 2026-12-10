# B1066 pause holds everything, not just new tasks

Reproduced on main's code: tests/test_pause_hold.py test_gate_and_merge_thread failed
("the merge gate is stopped where it is", "and the build under it") - before.txt. After the fix it passes - after.txt.

Done:
- pause_hold.freeze also stops `owned()` process groups: live merge gates (merge.gate_runs) and what a merge
  thread waits on (freeze.PROCS: fix/repair/release sessions, retests). thaw SIGCONTs them, no rerun.
- pause_hold.hold_start / go_on: a non-loop thread (merge, release) waits before starting any process while paused
  (freeze.run, merge_gate). The loop thread never waits (it reads the key that unpauses). A stop now lets it go.
- pause_hold.communicate: a gate's / fix session's time limit is moved on by the time paused, so a held gate is
  not killed as "ran past command_timeout" after Go on.
- Slot resumes and auto release already did not run while paused (tick returns early; end() skips auto_release).

Tried that failed: the child check first raced the gate's spawn (stopped before its child existed); the test now
waits for the child before pausing.

**Not verified**
- A real opentennis run with cargo: only the fake gate group in the test; same mechanism (killpg SIGSTOP).
- Adopted gates from an earlier run waiting in wait_gate use their recorded `until`; a long pause there could
  still end one at its deadline (not changed: rare, and that record's deadline is written by another run).
