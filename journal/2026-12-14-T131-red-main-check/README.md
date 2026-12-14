# T131: check F790 on a natural red main

Watched for a real, unforced red main on the projects (searched every project's run.log on omarchy-desktop and here for `filed (critical)` lines).

Found two on iFizBox (run.log on omarchy-desktop, 2026-12-11):
- 18:19:29 `B605: filed (critical): b7990e653a fails the gate on its own`; `F535: ... fails the gate the same way without it; held until B605 lands, not parked`. B605 ran, merged and was pushed at 18:21; at 18:21:31 `F535: B605 is no longer open; merging again`.
- 19:00:14 the same for B609 / B606 (merged 19:02, B606 merged again 19:02:14).

So on a real red main, one critical fix task was filed, the task being merged was held rather than parked, and it merged again once the fix landed. F790 works as meant. No code changed.

**Not verified**: the opentennis case itself (its main is green; breaking it on purpose would be destructive). The iFizBox cases run the same code path (red_main / red_queue), so this stands in for it.
