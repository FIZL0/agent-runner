# F715 run alone, and a long pause flagged

- New key `p alone` (from an agent: `agent-runner key "p alone"`; own_key adds the pids above it): the run is held
  like a pause, the asking session keeps going (B1054's KEEP), and the hold ends by itself when that session ends.
- A pause (or run-alone hold) older than 30 min is logged once; STATE carries `paused_since` and `alone`.
- Decided: no `pause --alone` flag, since cmds.py sits at its 1500-line cap and is outside this task's files.
- Test: tests/test_pause_hold.py test_alone (real processes, SIGSTOP/SIGCONT, killed session ends the hold).

**Not verified**: the status view does not yet show `paused_since` (status.py is outside this task's files); only the log line flags it.
