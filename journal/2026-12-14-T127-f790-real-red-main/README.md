# T127: run F790's check on opentennis with a real red main

- opentennis (ryha, omarchy-desktop) main is green now: its broken daily test was fixed by B1165 before this ran, and the run notes retries of B1157-B1159 after it.
- No real red main exists to watch, and breaking a person's project main on purpose would be destructive, so I did not.
- Ran the fixture check instead: `tests/test_merge_queue_run.py` passes (covers F790's red-main path).

**Not verified**: F790 on a real red opentennis main; it needs main to break by itself again (not possible to make safely here).
