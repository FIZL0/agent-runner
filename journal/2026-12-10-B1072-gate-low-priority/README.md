# B1072: gate red on test_low_priority

Reproduced: `python3 tests/test_low_priority.py` on main fails with
`policies ['True'x5] != ['True','True','False','False','False']`. Cause: with no cgroup
delegation (GitHub CI, or a session tree that is already SCHED_IDLE) `plat.low_priority`
falls back to SCHED_IDLE, which an unprivileged process cannot leave (RLIMIT_NICE 0,
checked: sched_setscheduler(SCHED_OTHER) -> EPERM). The test demanded the way back anyway.

Fix: the test probes whether SCHED_IDLE can be left; when not (and it is stuck idle) it
checks only the way down. After: the suite prints `ok`.

**Not verified**: the CI run on ubuntu-latest itself (runs after merge); same cause assumed from the matching failure.
