# B1213 Lab still serves an old version

## Findings
- The 13 `lab_chat.py` "processes" were, on inspection (`/proc/PID/status`), 11 zombies (State Z: dead, unreaped
  children of the run) plus the live lab; the 13:29 one was later replaced correctly (B1189's restart works for
  lab_chat.py/lab.py edits). Zombies come from start()'s no-port-line path: `p.kill()` with no wait (e.g. a lab slow
  to print its port in 20 s under load); stop_all had the same.
- Old version: the lab chat imports the checkout's `agent_runner` (tools/lab.py puts ROOT on sys.path), but
  B1189's rev_of only stamped tools/lab_chat.py and tools/lab.py, so a merge changing agent_runner/*.py never
  restarted the lab.
- Why B1189's check missed it: tests/test_lab_proxy.py stubbed `rev_of`, so it never tested what rev_of notices, and
  never looked at killed processes being reaped.

## Before (main)
`python3 tests/test_web_lab.py`:
    FAIL a new commit of the checkout's agent_runner is a new lab rev: False != True
    FAIL the failed lab is reaped: False != True

## Fix
rev_of adds the checkout's HEAD commit; the failed-start path and stop_all use _kill (kill + wait).
After: both checks ok; test_lab_proxy ok.

## Not verified
- The 11 existing zombies on this machine: only their parent (the running `run run --force`, pid of Dec 21) can reap
  them; they go when that run restarts. Not killed by hand (they are already dead).
- Live "change a lab file, open Lab" on the running run page: it runs installed code without this fix until it lands.
