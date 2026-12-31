# B1322: an adopted slot that had already finished is ended

- Cause: `slots.adopt` took over any live session in sN without looking at `slotN.end`; the Stop-hook waiter that ends a finished session went with the old run, and the stall check only ends a finished session once it reads as stalled, which a session showing "Working" never did.
- Fix: in `adopt`, when the slot's end mark exists, terminate the session; it stays in `procs`, so the next tick reaps it, `take_end` reads the mark, and the merge is queued as a normal finish.
- Check: tests/test_adopt_finished.py. Before the fix (terminate line commented out, main's behaviour): `FAIL B1322: an adopted session that already finished is ended — got [] want [4242]`. After: all checks passed.

**Not verified**: a real restart with a live claude session in a slot (the unit test mocks the mux and process); the reap-and-merge path after the end is the existing one, not changed.
- Merge with main put slots.py over test_runner's 1500-line cap; moved the check into agent_runner/adopt_finished.py (one call line in adopt).
