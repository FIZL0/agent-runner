# T338: run B1351's skipped check (stop now of a fix session ends its detached children)

Added `fix_stopped` to tests/test_reaper_more.py: a live run (freeze.RECORD set to a temp merge.procs) starts
merge.fix_session with a fake agent that leaves a setsid-detached sleep; stop_now.end_merges (the stop now's own
code, with its notes pointed at the temp record) ends it. Result: the session ends and the detached sleep is gone.
The check passes; no product change needed.

**Not verified**: the check on a real `run` process with a real agent (the test drives stop_now.end_merges in-process,
not `stop --force` from another process); a detached child is in its own session, so only the reaper can end it,
which is what the check shows.
