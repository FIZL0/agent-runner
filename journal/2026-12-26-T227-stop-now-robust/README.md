# T227: make tests/test_stop_now.py robust

The flake record (B1244's gate) kept no output, so the failing check is unknown; I read the suite for wall-clock races.

- test_fewer_slots waited a fixed `time.sleep(2)` for both sessions' transcripts before `s!`; under load a transcript
  can come later, and then no `.resume` is queued for slot 2. Now it waits until both transcripts exist.
- The checks after a stop ("the process is gone", "the gate and the session too", "gone", "its gate too", "landed",
  "with T1 on main", "on_exit runs") polled for 5 or 10 s for a process to be reaped or a detached hook to start.
  `stop --force` already waited for the run's end, so these are only reaping/scheduling delays; they now use the
  suite's SOON bound (25 s) as their deadline, so a busy machine does not fail them. They still end at once when met.
- test_freeze's thread order looked racy but every late path blocks in `freeze.point`, so it is left as it was.

Tried: reproducing with 16 busy-loop processes on 32 cores: passed, no repro.

**Not verified**: that the B1244 failure was one of these checks (its output was not kept).
