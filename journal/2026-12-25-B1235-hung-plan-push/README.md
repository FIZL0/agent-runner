# B1235: a hung git push stops the whole run

## Cause
- `plan._commit` pushed main (`_push`) while still inside `plansync.locked`, so the push's time was the lock's.
- `gitops._net` ran git with `subprocess.run(timeout=NET_TIMEOUT)`: on timeout only git is killed, and
  `communicate()` then waits for the pipes, which the credential helper child (`gh auth status`) still holds:
  the wait never ends. So the lock was held for ever.
- `plansync.locked` raised SystemExit after 300 s, which the run loop did not catch: the run exited.

## Before (main's code, tests/test_plan_push_hang.py, pre-push hook that sleeps standing in for the helper)
```
plan add: a push that never answers leaves the lock free, and add returns (B1235)
  FAIL plan add returns within seconds
         20s
  FAIL and succeeds
         got -9
```
(killed by the test at 20 s; the second test could not even import the guard.)

## Fix
- `plansync.after_unlock`: `_commit` queues the push to run once the plan lock is let go.
- `plan_push.start`: the push runs in a detached process (own session); the command waits up to 15 s
  (`AGENT_RUNNER_PUSH_WAIT`) to print its result as before, else says it goes on in the background.
- `_push`'s catch-up (rebase/merge onto the remote) now takes the plan lock itself; network steps stay outside.
- `gitops.run_group`: network git in its own process group, the whole group killed on timeout.
- `plansync.locked` writes `<pid> <argv>` into the lock file and raises `PlanLocked(holder)`.
- `plan_lock_wait.Guard` in `loop.go`: a PlanLocked skips the tick, logs the holder, notifies once past 10 min.

## After
All checks in tests/test_plan_push_hang.py pass (add returns in ~2 s, lock free, holder logged, run goes on).

## About "still broken after T134"
T134 (checked with `run plan T134`) is this repo's ticked check of F733d, fresh screenshots of the Review tab.
It only looked at page code and never ran a plan edit against a remote that hangs, nor a run waiting on a held
plan lock, so it could not see this bug; the orphaned slot in the report merely carried that id in lumen.

## Review follow-up
- `go()`'s `open()` is guarded too (a PlanLocked there retries instead of ending the run).
- each push writes its own log (`plan-push-<pid>.log`, removed once read); pids are appended, not overwritten.

## Not verified
- Windows: the process-group kill and detached push use POSIX sessions; on Windows only git itself is killed.
  No Windows machine here.
- A real `gh` credential helper hang: stood in for by a sleeping pre-push hook (same mechanism: a git child
  holding the pipes).
