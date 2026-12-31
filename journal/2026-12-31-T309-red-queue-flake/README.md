# T309: test_red_queue flake

All seven flakes named (B1324, B1327, B1286, T280 on 12-30; B1328c, B1323, R195 on 12-31 by 06:30) came before
two fixes that landed later on 12-31:
- T287 (08:21): each scenario in its own interpreter, so one scenario's merge-queue thread and globals can no longer act on the next one's checkout.
- B1335 (07:29): red_queue.check gets the gate's base, so an entry whose gate ran on the red tip and is checked after the fix landed is requeued, not parked (the product race behind "nothing parked" / "both landed once the fix was in").

The failing output found (fixer.log, 12-26) was exactly those two checks.

Checks run here:
- 5 runs in a row beside 8 busy loops and the other slots: all passed.
- 4 copies at once, 3 runs each, beside 40 busy loops (32 cores): 12/12 passed.

No code change: the races are already gone on main.

**Not verified**: none; whether it flakes again in a real merge gate shows only over the coming days (the runner's flake tracking reopens a task if it does).
