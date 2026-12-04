# B990 a CONFIRM's dir glob held every bug task

- Reproduced: new test_unchecked_globs in tests/test_sched.py failed on main (B987 with dir/** held by F543's dir/**; a 2020 CONFIRM still held).
- Fix in sched.py: unchecked_holds drops whole-directory globs from a CONFIRM's files, skips a CONFIRM whose latest "(asked ...)" is over 24h old (confirm_stale), and the status reason reads "waits for your check on F543".
- Chose named files on the CONFIRM's line instead of reading the merge's touched files: simpler, and a dir guess was the whole bug.

**Not verified**: that the live run now starts B987 — the live runner runs main's code until this merges.
Next: none.

Review: trimmed the status words to exactly "waits for your check on F543". Kept named files instead of the merge's touched files: a confirmed task's branch is merged and often gone, so its touched list is not reliably readable; the line's named files are what it declared. Stamps are local time (plan.py writes datetime.now()), so mktime matches. status.py needed no change: the reason text comes from sched.explain.
