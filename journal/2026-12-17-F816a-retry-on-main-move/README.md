# F816a: retry a conflict-parked task when main moves

- `sched.auto_retry` now asks `main_moved`: a task whose last park reason says "conflict" is started again once per new head of main (MAIN_SEEN, AUTO_RETRIED keyed with the head), ahead of the PARK_LIMIT block.
- At the park limit a conflict park waits one idle turn for main to move before `block_parked` asks the person; red-gate parks block as before.
- Hooked only inside auto_retry (sched.py), so it runs when the loop is idle; no loop.py change (not on this task's files).
- Test: tests/test_sched_main_moves.py (mocked git/plan); tests/test_sched.py still passes.

**Not verified**: a live run with a real conflict and a moving main (needs a running loop); covered only by the mocked test.
