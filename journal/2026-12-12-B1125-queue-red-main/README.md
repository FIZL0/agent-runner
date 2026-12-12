# B1125: merge queue holds tasks while main is red

- Reproduced: ran test_red_main with merge_queue=true on main's code: 5 checks failed (B1 parked, no fix filed).
- Fix: QueueRun takes `red` and `fix_open`; a failed gate whose failing lines all fail on the branch alone
  (merge_run.queue_red, reusing red_main.base_run/file_fix in a kept `red-main` worktree) holds the entry: no
  repair, no try counted. One critical fix is filed (critical = first pick and urgent in the queue). Each tick
  requeues held entries whose fix is no longer open. Same test now passes in both modes.
- Not done: unblocking tasks parked earlier for the same failure (no reliable way to match their BLOCKED text).

**Not verified**: a real run with many held tasks; the main-alone gate runs inside the queue tick (cached per
commit), so the queue waits for it once per main commit.
