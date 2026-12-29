# B1294: the gate fails on main in tests/test_stop_now.py

The quoted "ok a failure has the --bad edge" was only the last line of test_answer_toast; the suite that failed next was test_stop_now.

## Before (main, 9fefd492f)
- `python3 tests/test_stop_now.py` alone: 5 FAILED (run stopped / by itself / the stop is over / run.log says so / and recorded); the stop took 18-20 s and the command had to kill the run.
- Timing logs in stop_now.stop() showed the run hung right after ending sessions, in `containers.stop_run()` (B1248a, new on 2026-12-26).
- Cause: `containers.real(eng, shims='')` returned the container shim itself when the shims' folder is on PATH (it is, for every slot) and AGENT_RUNNER_CONTAINER_SHIMS is not set (tests strip AGENT_RUNNER* env). The shim then execs itself for ever: `env -u AGENT_RUNNER_CONTAINER_SHIMS .runner/container-shims/docker ps -q` ran 10 s until timeout.
- New check in tests/test_containers.py failed on main: "FAIL the shims are not the real engine..." and "FAIL a shim run without its env does not call itself (ran on for 20 s)".

## Fix
- `real()` skips any candidate that is one of our shims (by its content), so the engine found is always the real one.
- stop_now.watch marks run.pid `stopping` as soon as it sees a stop now (so `stop --force` waits HANG, not BEGIN, on a loaded machine); cleared again if taken back.
- test_fewer_slots: "the run ends" waits 60 s, not SOON: it checks it ends, the speed checks are elsewhere (it failed once under load ~145 on 32 cores).

## After
- tests/test_containers.py: all passed; tests/test_stop_now.py: rc 0 (load ~145).

## Why B1250's check missed it
B1250 fixed a different failure (the idle audit race in its own suite) and its gate ran before/without this; B1248a's container stop landed the same day, and test_stop_now only hangs when the shims' folder is on PATH without its env var, i.e. when the gate runs inside a slot.

**Not verified**: none beyond the full gate, which `done` runs.
