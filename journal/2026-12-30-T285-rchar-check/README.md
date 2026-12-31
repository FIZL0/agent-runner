# T285: run B1319's skipped rchar check

Added to tests/test_slot_headers.py: a 100 MB slot log, indexed once, then 60 polls
(last_session + resumes) with ~10 KB appended before each, measuring /proc/self/io rchar.
Result: rchar 578,334 bytes over the "minute" vs 105,050,028 bytes log; grew 578,220.
So reads match appended bytes only. Test takes ~0.3 s (polls are not spaced a real second apart).

**Not verified**: a live run's process over a wall-clock minute (simulated in-process instead; same code path).
