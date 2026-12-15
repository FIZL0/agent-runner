# B1169: a red-main fix does not wait for a finished task on its files

- Added `Held.red_fixes` (open critical tasks whose text has red_main.MARK, "fails the gate on its own") and
  `red_fix_passes`: such a fix passes over a finished task of this run (in the merge queue or in its repair,
  which runs inside the merge, not a slot). A running task still holds it; a plain critical task still waits.
- Test `test_red_fix_first` (B1166 / B1164 pair).
- Before (main's behaviour, simulated by setting `red_fix_passes` to always False): `choose` returned None,
  the fix held -> `TypeError: 'NoneType' object is not subscriptable` at the 'starts at once' check: FAILS.
- After: tests/test_sched.py all checks passed.

**Not verified**: a live run with a real red main (needs a broken main); the unit test covers the pick.
