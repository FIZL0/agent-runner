# T172: a real fix session resolving a merge-queue conflict

Ran F816's skipped check: `real_fix.py` (here) reuses `conflict_repair` from
tests/test_merge_queue_run.py (task/Q2 and main both change shared.txt) but hands the conflict to the real
`merge.refix`, i.e. a real Claude Code fix session, with the real login (the test harness hides
CLAUDE_CONFIG_DIR; the script puts it back after loading the suite).

Result (out.txt): the session resolved shared.txt to `main\ntask\n` in ~19 s, committed the merge
`Q2: merge into main`, task/Q2 moved to it and the entry was requeued. No person asked. No code change needed.

Tried and failed first: importing the suite ran its whole report (sys.exit at the end): now exec'd without
its tail; then the session exited 1 because of the harness's empty CLAUDE_CONFIG_DIR (not logged in).

**Not verified**: a conflict needing real judgement (two edits that truly contradict) — this one was a
simple both-sides merge; the real run's own queue path (`_queue_repair` under a live run) was not driven,
only `_repair_in` directly.
