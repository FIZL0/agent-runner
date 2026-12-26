# T232: live run where stale repairs let a due restart go and are merged again

Read `.runner/run.log` (2026-12-26). B1239's fix (`stale_repairs`, `restart_holders`) landed on main at
07:02:00. Since then the live run has had no restart on changed code while a merge queue entry sat out for a
repair: the only restart in the window (06:37:33) was `agent-runner stop --force`, before the fix landed
(R117 and B1239 were re-merged after it and landed 07:02, but that does not exercise the fix).

Staging one would mean a forced failure plus an upgrade restart in the person's live run; not done.
Blocked with `--until date:` so it reopens and reads the log again once more runs have happened.

**Not verified**: the live check itself: no such event in the log yet.
