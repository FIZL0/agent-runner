# T232: check B1239 live (stale repairs do not hold the restart; the restarted run re-merges them)

What I did: read .runner/run.log around B1239's landing.
- 06:29:50 B1255 went out of the merge queue for a repair (stale: no repair session ran for it).
- 06:37:33 the run restarted (a `stop --force` then a fresh start, not the automatic restart on changed code).
- 06:37:39 the restarted run found B1255 "finished, not merged yet; merging it now"; it landed at 06:59:05.
So the second half (the restarted run re-merges a stale repair) is seen live.
`python3 tests/test_merge_run.py` covers the first half (a stale repair does not hold a due restart).

**Not verified**: an automatic restart on changed code that was due while a stale repair sat in the queue
has not happened live since B1239 landed (no "restarting between merges" line after 2026-12-25T23:46);
it depends on run timing that cannot be forced here without disturbing the live run of other slots.
