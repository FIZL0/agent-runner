# B992 retry of B990's skipped live check

- reproduced: no. B990's fix (whole-directory globs and day-old CONFIRMs hold no bug task) landed at 09:52; at 10:10 the live `run status` shows B987 and B957 running (s1, s3) and B210a merging, all formerly held by F543's `agent_runner/page/**` / B166a's CONFIRM. The idle state can no longer be shown on main.
- B990 skipped only the live check ("the live runner runs main's code until this merges"); that check is now done above, so no code change was needed.
- The status words come from sched.explain ('waiting for your check', 'waits for your check on F543'); status.py needs no change.

**Not verified**: none.
Next: none.
