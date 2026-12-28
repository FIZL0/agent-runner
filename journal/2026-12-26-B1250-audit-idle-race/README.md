# B1250: test_audit "idle: one first audit, by area, once" fails under load

Why B1249 missed it: B1249 fixed a different failure (test_off_limits, node under mise); this one only shows under load, and test_audit passed alone.

Cause: in test_busy the first `loop_after.after()` starts the real until-watch thread, whose `auto_decide.run_round` takes MERGE
in the main checkout. Under load it still holds MERGE when the second `after()` reaches `audit.tick`, so `queue` returns ''
but LOOKED is set, and the third `after()` is inside LOOK_EVERY: no audits queued (got 0, want 4).

Before (main's code): /tmp/b1250_repro.py runs test_busy with auto_decide.run_round holding MERGE 1.5 s:
`FAIL idle: one first audit, by area, once  got 0  want 4`.
After: the test mocks `until_watch.tick` (as it already mocks the other ticks); the same repro and the whole suite pass.

**Not verified**: the full gate under real load (the runner's merge gate runs it).
