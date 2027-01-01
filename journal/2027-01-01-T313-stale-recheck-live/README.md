# T313: live check of B1332 (re-check a task on the new main when main moved 20+ commits)

Checked in the live run's log (`.runner/run.log`, 2027-01-01) instead of staging a new run: B1332 was already live there.

- Fired for 7 tasks: F890h, F927, B1368, B1370, B1296a, F933 ("main moved by more than 20 commits while it waited; checking it again").
- Passes: F927 and B1368 were re-checked, passed and landed (01:14, 01:31).
- Failures caught: F890h (01:11) and B1370 (01:40) failed their quick checks on the new main and were kept out of the merge stack ("sent back to its session, not into the merge").
- Finding: in both failures the park step (`git branch -M task/<ID> wip/<ID>` in loop.py) failed, so they showed as LEFT FOR A HUMAN, not as a task back with its session. Both were picked up again later (B1370 at 06:17, F890h at 03:44). git's error is not logged, so the cause is unknown; a plain rename of a branch checked out in another worktree works here (git 2.56.1). Filed as B1377.

No code changed.

**Not verified**: why the rename failed (git's stderr was not logged); B1377 adds that.
