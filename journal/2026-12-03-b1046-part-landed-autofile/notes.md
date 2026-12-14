# B1046: part-landed files the rest instead of asking

- Reproduced: new test_part_files_rest failed on main's code (before.txt: 5 failed, task blocked on a DECIDE).
- Fix: part_landed._file_rest files `<title>: the rest of <id> (its session said: <last finish summary>) | files: …`
  as a split (<id>a, keeps the queue place), ticks the original, commits, notes and logs. When the task has no
  title to build text from, the old DECIDE ask stays (test_part_card now covers that fallback). after.txt: all pass.
- Decision: the follow-up is a split id (T2a) so it keeps the original's place in the queue.

**Not verified**: a live run landing a real part task (covered only by the suite's temp repo).
