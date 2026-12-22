# F829b spare pacing

- `spare.pace(weekly%, hours left)`: unused %/h <0.3 → 1, <1 → 2, <5 → 3, else 4 (MAX_OPEN). Matches the brief's examples (30% used/6 d: 2; 60% left/2 h: 4).
- `verdict` takes a list of open (spare) tasks (a str still works) and holds when the count reaches the pace. Session cap and all other rules unchanged.
- `queue` counts the union of claims (all projects on the login) and this plan's open (spare) tasks.
- `tick` uses new `room(run)`: with sessions running, queues only when a slot is free and `pick` has nothing (no queued work preempted); with none running, audit.idle as before.
- Kept the 24 h window for `spare_limit = true`; pacing is what lets several open at once. With `now`, pacing applies at any distance.
- Tests: pacing cases, verdict at pace 2/4, 4 queued then hold, cross-project count, room cases. Old one-at-a-time tests patch pace to 1.

**Not verified**: a live run with several slots queuing spare tasks (needs real Claude usage near a reset); covered by unit tests only.
