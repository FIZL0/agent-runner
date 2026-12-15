# B1171 parked merge reason names the failing suite

Reproduced (obvious code fix): merge_run.py set the reason to the gate output's last line. On main, for the
gate output in tests/test_park_why.py the reason is `its gate failed: FAILED or timed out: tests/test_x.py`, and
when anything follows (an 'ok' line) it shows that 'ok' line; the suite's FAIL line is never quoted. The test
fails on main (park_why.gate_reason does not exist there: ImportError/AttributeError).
Fix: park_why.gate_reason gives 'tests/test_x.py: FAIL: ...' (first FAIL line in the failing suite's section),
used by merge_run.py (the place the reason is made; merge.py did not need a change).
After: tests/test_park_why.py passes; tests/test_merge_queue_run.py passes.

**Not verified**: a live parked merge's card (needs a real failing merge); covered by the unit test.
