# B1229 restart deadlock

Cause: a due restart fires only when no merge is under way (`upgrade_tick`), while `hold_merge` held the finished
critical fixes; merges under way waited on those fixes, so neither side moved.

Fix (loop_upgrade.py): a critical task (open, level critical on the run branch) is never held; once the due restart
has waited `[run] restart_wait`, held merges start anyway with one log line, and no new finish is held.

Check: tests/test_loop_upgrade.py. Before (main's code, `git archive main` into /tmp/b1229main): FAIL critical fix
is not held, FAIL held merge past restart_wait merges, FAIL one log line. After (this branch): all ok.

Chose "merge anyway" over "force restart": a forced restart would kill the merges under way.

**Not verified**: a live run reproducing the 70-minute stall (needs a red main and a code change at once); the unit
test stands in for it.
