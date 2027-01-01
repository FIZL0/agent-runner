# B1351 fix and repair sessions leave processes behind

Why B1314's check missed it: its test ran a session under the slot shim and a gate under reaper.py; fix and repair
sessions (merge.fix_session) go through freeze.run directly, under neither, and on a time-out freeze.run SIGKILLs
the group, so nothing ended a setsid-detached child (the `run page-only --handed` seen on rycs, parent init).

Before (main code): new tests/test_reaper.py test_fix_session, fake fix_cmd whose child detaches with setsid:
  FAIL f1: its detached process is gone
  FAIL f2: its detached process is gone   (f2: the session times out)
Fix: reaper.session_argv (argv form of gate_argv, `reaper.py -- argv...`), and reaper.stopping, which on a
time-out/stop SIGTERMs the reaper's group and waits up to 15 s for it to end what it started before freeze.run's
SIGKILL. fix_session uses both. After: both ok; test_merge_queue_run passes.

Other starters (done's gate, review sessions, before_start, on_exit, until checks, watchers): not done here, filed
as B1368 (high) to keep this change to its files.

**Not verified**: a stop now (freeze's stop) of a fix session on a real run: freeze's stop path may SIGKILL the
group without the SIGTERM first; covered only for time-outs. Not run on rycs itself.
