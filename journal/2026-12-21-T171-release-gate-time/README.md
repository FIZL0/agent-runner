# T171: B1187's skipped check, a real release's gate time in the merge queue

Checked the first real release after B1187 landed: V96 (0.133.0), from .runner/run.log:

    06:47:18 V96: finished; in the merge queue (1 of 1)
    06:47:20 V96: the release only bumps the version and CHANGELOG; its gate runs no suite (B1099)
    06:47:21 V96: landed on main

3 seconds in the merge queue (V86 took 18 min before). The short gate ran. No code change was needed.

**Not verified**: V96 was alone in the queue (1 of 1), so this run did not show the batched case (a release beside code tasks). B1187's tests in tests/test_merge.py cover that case.
