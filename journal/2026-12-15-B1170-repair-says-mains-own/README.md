# B1170: a repair session saying "main's own" holds the merge

- Repro: added t_repair_says_mains_own_holds to tests/test_merge_queue_run.py (fake repair session: first answer
  commits nothing, last line `MAIN: check.py`). On main's code it failed: fails on main: "Q2 was held for a fix",
  "Q2 not parked", "the critical fix is filed on main", "Q2 landed once back in the queue" (Q2 parked as wip/Q2).
- Fix: the repair prompt's step 4 asks for a last line `MAIN: <tests>` when the failure is the branch's own;
  red_queue.said_mains_own reads fixer.log (also a last line saying "main's own"), files or reuses the critical
  fix via file_fix, and merge_run._repair_in returns that fix so the entry waits like a red main.
- After: the same suite passes, all checks.

**Not verified**: the non-queue merge path (merge.py tries) still counts such an answer as a failed repair; the
task named only the queue's files. A real agent's answer format was not tried live (needs a real red main).
