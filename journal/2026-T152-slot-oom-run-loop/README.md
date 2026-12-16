# T152: a whole run loop killed for memory

Added `test_run_loop` to tests/test_slot_oom.py: a real `run once` in a temp repo, the task's session is the
harness loop on a fake provider (test_no_claude's helpers), every step a bash memory hog, slot cap 300 MB.
Seen: run.log says "killed for memory (peak 300 MB)", "resumes in this slot", then "blocked: ... 2 times";
TODO.md gets the DECIDE block. Passes here (systemd user scopes + node).

Tried first: a hog growing by 16 MB steps; MemoryHigh (90% of the cap) throttles it, each kill took ~2 min and
the 300 s timeout cut the run. One 600 MB write at once is killed in seconds.

Found nothing broken in runner.py/config.py: F810's wiring works end to end.

**Not verified**: on machines with no node or no systemd user scopes the test skips (prints SKIP).
