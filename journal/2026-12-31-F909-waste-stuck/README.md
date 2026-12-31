# F909 waste watcher, part 2: work that spins or stands still

Did: `agent_runner/waste_stuck.py` with four findings (spin, queue, idle, hog), each told once to the
project's Needs you as a device alert (vitals.push_alert, as vitals' alerts go) and dropped when it clears
(told again if it comes back; a push that reaches no running run is retried). `waste.Watcher.tick` calls it
(`look_stuck`) when watching the real /proc. The run's start (`loop.run`, after `stop_now.begin`) arms faulthandler on SIGUSR1 into
`<notes>/stacks.txt` (first put in `slots.single_run`, but that pushed slots.py over test_runner's 1500-line cap); a spin finding sends SIGUSR1 and names the file.

Decisions:
- Runs are the runner processes that are not `--slot-shim` hosts; sessions are processes with `--session-id`/`--resume`
  (harness) or a claude with the session id in its environment, under a run or a slot shim. Control sessions
  (control*.job shims) are left out of "idle": they wait for the person by design.
- A session's "turn" is the latest change of its transcript or its `<notes>/<sid>.*` files; no record → not reported.
- "Hog" only when the process's stdout is a regular file (a pipe cannot be read for "no output").
- Queue "held": paused, stopping, usage resets, suspend failure, or an entry testing/wait/waits/paused/repair/passed.
  There is no shortage field in STATE that I found; a memory shortage would show as no gate and could be told
  after 30 min.

Tried: first run detection matched every slot shim (40 "runs" on this machine); fixed by leaving shims out.
Claude-harness sessions had no CLAUDE_CODE_SESSION_ID in their environment, so sessions are found by argv too.

Checks: tests/test_waste_stuck.py (fixtures for each finding, and a real child process armed and made to spin
is reported with a stack naming its spinning function); tests/test_waste.py still passes. `observe()` run on
this machine: 6 runs, 2 slot sessions, ~100 processes.

**Not verified**: a finding reaching Needs you on a live run page (would need a run stuck for 10+ minutes; the
push path is vitals' existing one). A busy test machine can give the spinning child under 80% of a core; the
test then checks only the stack.
