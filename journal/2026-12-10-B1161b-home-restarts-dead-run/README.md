# B1161b: Home restarts a run that died without a stop

- Added `RunWatch` in `agent_runner/home.py`: Home's service looks every 20 s; a run it saw up whose run lock is now
  free, with no `run stopped` last in events.jsonl, gets a run.log line ("the run died without a stop (WHY)…") and is
  started with Home's start. WHY comes from the user journal (`run-*.scope` Result / OOM lines), else "no exit status
  found in the journal".
- Decisions: only runs this Home saw up (no restart loop for a run that cannot come up); projects with restart
  policy `no` (F728) stay down.
- First journal filter matched unrelated `--scope` command lines (foot launches); narrowed to lines starting `run-`.

## Reproduced
Before (main's home.py, new test `died_run_is_restarted`): fails, `AttributeError: module 'agent_runner.home' has no
attribute 'RunWatch'` — main has nothing that restarts a killed run. After: the test kills a real process holding
run.lock; the watch starts it again and run.log says `died without a stop (Result: oom-kill)`; passes.

## Not verified
- A real oom-kill of a live run under agent-runner-home.service: not done, it would kill a working run on this
  machine; the journal parsing was run against this machine's real journal (a week, nothing matched: no run died).
- The failing run on main leaked the stand-in lock holder (sleep 600), which ends by itself in 10 minutes.
