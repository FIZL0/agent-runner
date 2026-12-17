# B1174: a slot's memory cap no longer makes systemd-oomd close other apps

**Cause.** `plat.slot_scope` set MemoryHigh at 90% of MemoryMax. A hog that reached it was throttled, not killed.
The stall counts as memory pressure of the whole `app.slice`; above 60% for 10 s, systemd-oomd kills a scope there,
and not always the hog's.

**Seen on main (before the fix).**
- systemd-oomd's log, 2026-12-15 22:00 to 23:03: "Marked ... for killing due to memory pressure for ... app.slice"
  (60 to 73%) names KeePassXC, Syncthing, ZSTray and a terminal, in between `agent-runner-slot1-*` scopes. The
  machine had plenty of memory free when looked at (49 of 124 GB available, swap unused).
- Kernel log, 2026-12-17: the hog of `tests/test_slot_oom.py` started 15:56:43 and was killed 15:57:59 (76 s).
- `tests/test_plat.py` with the new check, on main's `plat.py`: `FAIL no MemoryHigh: a stalled hog makes
  systemd-oomd close other apps (B1174)`, exit 1. Its live part was skipped for that run (no user systemd in its
  environment), so as not to have a real app closed again.

**Fix.** No MemoryHigh. MemoryMax and MemorySwapMax=0 stay, so the kernel kills the hog at the cap.

**After.**
- `tests/test_plat.py`: passes in 0.6 s, live hog included, Result=oom-kill.
- `tests/test_slot_oom.py`: passes in 42 s, whole run loop included.
- No systemd-oomd kill in its log during these runs.

The tests still kill hogs on purpose, so a desktop that announces out-of-memory kills still shows those.

**Not verified**: none
