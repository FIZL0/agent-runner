# B1001 Pause holds everything in place

Next: try Pause on a live run with a working task and watch `ps -o stat` show T, then Go on.

## Reproduced
`tests/test_pause_hold.py` on main's code: 5 FAILED (agent not stopped, slot and after steps ran while paused,
the old words "no new tasks start" on the page). After the fix: all checks pass.

## What I did
- `agent_runner/pause_hold.py`: `freeze(procs)` SIGSTOPs each running session's process group once; `thaw(procs)`
  SIGCONTs them and touches their transcripts so the held time does not count as a stall on Go on. Its first call in a
  run also continues sessions an earlier, paused run left stopped.
- `loop.Run.tick`: while paused (and no stop-now) it freezes, writes the state and returns: no top, slot, reap, merge,
  after or goal step. A stop now (`s!`) while paused thaws first, then stops as before.
- Words: Status "Paused: everything held."; Work controls "Paused: everything held"; the `p` log line and the no-commits note.

## Not verified
- A real run paused with a real agent (Claude Code in tmux): the test uses a stand-in process in its own session.
  Not done because starting a run here would take slots from the live runner.
- Merges already under way when Pause is pressed finish (a thread cannot be stopped); new ones do not start.
- Windows: no SIGSTOP, so there Pause only holds the run's steps.
