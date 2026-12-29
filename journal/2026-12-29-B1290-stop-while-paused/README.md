# B1290: a stop on a paused run stayed "Stopping" for ever

## Cause
run.log: every run was paused on 2026-12-28 15:24 ("paused: everything held"). Stop all then asked a gentle
stop (`stop`), which waits for the running tasks and merge gates to finish. A paused tick returns before any
step runs (loop.py, B1001), so nothing ever finishes: the run sat on Stopping, its slots on "Working" and its
gates on "Gate running" with times counting up (1100-1200 min = the pause's length). Pause plus stop also
showed both resume buttons (Go on for the pause, Take the stop back for the stop).

Why B1239's check missed it: it tested a stale repair entry on a restarted run, never a stop asked while
the run was paused.

## Check, before the fix (main's code)
tests/test_pause_hold.py test_stop_while_paused: paused run, gentle stop asked, one tick:
  FAIL the gentle stop becomes a stop now, by the same asker (got [])
  FAIL and the run ends this tick, not held by the pause (got 0)

## Fix
loop.py tick: paused and stopping, not yet forced: the stop becomes a stop now (STOP.force, same asker).
The agents are already held; stop_now ends them and each resumes in the next run. Same test passes after.
The other suites' tick mocks now also mock `stopping`.

## Not verified
- The run page by hand after a Stop all on paused runs: the running runs pick this up only on their next
  upgrade/restart.
- Times climbing on a paused (not stopped) run: left as is; filed as a follow-up.
