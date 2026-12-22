# T116: real I/O-bound tool vs the stall check

Added `test_stalled_real_io_tool` to tests/test_watch.py: real processes (sh -> python child writing 200 B every
0.25 s with ~no CPU, vs a child that only sleeps), real /proc CPU and wchar reads, a 3 s limit over 8 s of real time.
Result: the writing tool is never called stalled; the silent one is. stalled()'s T100 output-growth logic holds on real /proc.
No code change was needed.

**Not verified**: a real Claude session with a tool running past the real 65 min limit (would take over an hour of a
slot; the scaled-down real-process test covers the same code path, only the limit differs).
