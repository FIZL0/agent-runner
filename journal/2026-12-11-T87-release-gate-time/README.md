# T87 release gate time

First attempt (2026-12-11): no release since B1099; blocked --after V86.

## Measured (2026-12-21, from .runner/run.log)
- V86 session: 05:07:23 to 05:32:47 (25 min, 6 calls; two restarts onto new main code while it ran, so most of that was waiting in its own `done` gate).
- V86 merge queue: 05:32:47 into the queue, 05:51:01 landed: **18 min** (V84 was 20 min, V85 34 min).
- The merge was batched with F823c (finished 05:37:25), a code task whose full gate ran (and failed at 05:47:23). So the version+CHANGELOG-only short path of B1099 never ran alone: the release's wait was set by the code task batched with it.

Finding: still slow, because of batching and not the release's own diff. Filed a follow-up to merge a release in its own batch.

**Not verified**: a release merged on its own (none yet) to show the short gate alone.
