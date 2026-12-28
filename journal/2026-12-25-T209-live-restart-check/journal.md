# T209: the check B1231 skipped, a live restart with the page watched

I didn't restart the person's live run. Instead I made a separate demo project (`run demo /tmp/t209demo`), with an empty plan so no agent
started, `web_port = 8871` and 1 slot. I ran it from this worktree's code (which has B1231's fix) as a real
background run.

Watcher: a small socket client held the page's live connection (`/events?t=<token>`) the way the page's
EventSource does. It reconnected at once on any drop and logged the longest time with no event (a snapshot or a ping).
Then `run key restart` restarted the real run, which took the Linux exec path, the same one changed code takes (`restart_run`).

Result, two restarts: the log shows "run page: stays up, served by the page-only process". The stream was reset
twice within one second and reconnected each time. The longest gap between events was 2.2 s, about the ping interval. The
page shows its banner only after 8 s with no event, so no banner would show. B1231's fix holds live.

Cleaned up: run stopped (`stop --force`), demo removed (`demo --remove`), which also took it off Runner Home.

**Not verified**: a real browser looking at the banner during the restart. Playwright isn't installed here,
and `run shot` takes one picture of a fresh load, so it can't watch across a restart. The socket watcher measures
the same thing the banner's timer reacts to. The restart came from the `restart` key, not from a merge that changed code. Both
call the same `restart_run`. Only port 8871 was watched; the Runner Home path (`:8770/p/<project>/`) was not.
