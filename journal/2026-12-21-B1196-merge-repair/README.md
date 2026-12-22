# B1196 merge repair step fails

Repair logs (.runner/run.log, .runner/fixer.log, 2026-12-13..15) show two causes:
- T116 (both tries) and F797 (try 1): the gate "could not run: task/X conflicts with the stack" (a clash
  with another queued task, CHANGELOG.md). The repair worktree merges the task onto main cleanly, so the
  repair session had nothing to fix and committed nothing (sessions ended in ~10 s). Even with F813's retries
  and F816's conflict fix session, the current code still sends this to repair sessions that commit nothing.
  Fix: `_repair_in` requeues an entry whose why/gate output says it conflicts with the stack.
- B1141 (both tries): the session amended its fix into the merge ("rewrote the merge"). Fix:
  `merge_retry.on_top` keeps a rewritten clean tree that differs from the merge as one commit on top.
- F797 try 2 and T151: failing tests (test_merge_queue_run, test_plat "the other slot goes on"); the
  sessions committed nothing and gave no FLAKE line. These predate F813 (retry with the last why, up to 4
  sessions), which already covers them; nothing more changed for them.

## Before (main code)
tests/test_merge_queue_run.py: FAIL no repair session for a conflict with the stack that main does not have;
FAIL Q3 went back in the queue. tests/test_merge_retry.py: FAIL a rewritten merge with a fix in it is taken,
no new session (and the two checks after it).
## After
Both suites pass.

The 4 tasks are unblocked (`plan unblock`) after done so they run again with the fixed repair.

**Not verified**: the 4 tasks actually landing; that happens in later runs after this merge.
