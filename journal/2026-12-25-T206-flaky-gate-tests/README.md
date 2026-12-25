# T206 flakiest gate tests made deterministic

- fixer.log: real flakes were in test_merge_queue_run.py (run_project tests: "Q1 and Q3 landed", "Q2 was held for a fix").
  test_settings.py failures there were F838's own change (fixer said so), not a flake; test_control.py had none recently.
- Cause found: the three run_project tests (and the conflict tests) all used task ids Q1-Q3, while merge/join keep
  module-wide state by task id (LANDED, WAITING) and queue driver threads outlive a test. Each test now has ids of its
  own (P*, A*, M*; not R*, which reads as research). Files on main are read from main's tree (ls-tree), not the index.
  Failures now print the run.log tail.
- gate(): the fake gate's `sleep 0.6` (peak of 3 by luck) became waiting until the wanted peak is seen (30 s cap).
- Deadlines widened (waits on conditions, not paces): run_until_empty 600, thread join 600, loops 300; control 120/60.
- Tried: reproducing alone and with 8 copies of the file / 4 suite copies: no failure before or after (machine is fast).
- Check: 4 copies of the whole suite running, each file 5x in a row: all pass (mq 14-15 s, control 6 s, settings 1-2 s).

**Not verified**: that the old failure came from the shared ids; it never reproduced here, so the fix rests on reading
the failing logs (cross-talk lines from another test's Q2 in the B1170 run).
