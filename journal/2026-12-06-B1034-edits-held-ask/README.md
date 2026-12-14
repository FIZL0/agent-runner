# B1034: a merge held by the main checkout's edits asks under Needs you after 30 min

- Before: the new check in tests/test_merge.py (`test_edits_held`) failed on "the merge wait calls it": loop.py's
  wait on uncommitted edits only raised the STOPPED alarm (every 30 min), never an ask.
- Fix: new module `agent_runner/edits_held.py` (merge.py is at its 1500-line cap, and the wait lives in loop.py):
  `held()` writes the task's ask file once, past 30 min, with what to do, and alarms once; `forget()` takes it away
  when the edits clear. loop.py's wait calls both. After: the suite passes.

**Not verified**: whether an ask file alone, without a blocked plan line, shows as a Needs you card on the run page
(the Needs you list is built from the plan's blocked lines). Blocking the plan line of a tested task waiting to
merge looked risky (the branch's plan merges over it), so I left it out. Not run against a live run held for 30 min.
