# T232: live run where stale repairs let a due restart go and are merged again

Read `.runner/run.log` (2026-12-26). B1239's fix (`stale_repairs`, `restart_holders`) landed on main at
07:02:00. Since then the live run has had no restart on changed code while a merge queue entry sat out for a
repair: the only restart in the window (06:37:33) was `agent-runner stop --force`, before the fix landed
(R117 and B1239 were re-merged after it and landed 07:02, but that does not exercise the fix).

Staging one would mean a forced failure plus an upgrade restart in the person's live run; not done.
Blocked with `--until date:` so it reopens and reads the log again once more runs have happened.

**Not verified**: the live check itself: no such event in the log yet.

## Earlier pass: check B1239 live (stale repairs do not hold the restart; the restarted run re-merges them)

What I did: read .runner/run.log around B1239's landing.
- 06:29:50 B1255 went out of the merge queue for a repair (stale: no repair session ran for it).
- 06:37:33 the run restarted (a `stop --force` then a fresh start, not the automatic restart on changed code).
- 06:37:39 the restarted run found B1255 "finished, not merged yet; merging it now"; it landed at 06:59:05.
So the second half (the restarted run re-merges a stale repair) is seen live.
`python3 tests/test_merge_run.py` covers the first half (a stale repair does not hold a due restart).

**Not verified**: an automatic restart on changed code that was due while a stale repair sat in the queue
has not happened live since B1239 landed (no "restarting between merges" line after 2026-12-25T23:46);
it depends on run timing that cannot be forced here without disturbing the live run of other slots.
