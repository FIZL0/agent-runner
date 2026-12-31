# B1347 part bookkeeping takes LANDING

- land.record_landed now holds state.LANDING (acquire, timeout 600 s, as a stop can leave it held) around part_landed.after_part, which edits and commits plan/TODO.md in the main checkout. red_queue.file_fix already holds LANDING, so the two take turns.
- Dropped T302's after_part wrapper in tests/test_merge_queue_run.py t_repair_says_mains_own_holds; the test now relies on the product lock.
- Callers checked: merge.py:839, merge_run.py:534 and stop_now record_landed all call record_landed outside LANDING (no self-deadlock; Lock is not reentrant).
- Reproduced: obvious — after_part commits TODO.md with no lock while file_fix holds LANDING; the race was never reproduced here (T302 says 8 parallel runs pass), so it is fixed by reading the code.
- test_part_landed.py and test_merge_queue_run.py pass.

**Not verified**: the flake gone under the real merge-gate load (it never reproduced on this machine).
