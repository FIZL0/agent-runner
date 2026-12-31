# T301: make tests/test_reaper.py robust under load

- The race: `test_gate_asked_again` asserted the stopped gate ended within 1.4 s of wall-clock time; a loaded gate machine misses that. Now it checks the gate took the short grace (under `reaper.GRACE`, 3 s, the other path) and, statically, that `STOP_GRACE` is short of the 1.5 s forced stop.
- `wait_pid` deadline 10 s -> 60 s: only a deadline for a broken run (it returns as soon as the file appears); Python start-ups under load can take seconds, and a 0 pid failed later checks.
- Suite passes alone.

**Not verified**: the original failure log from T291's gate was not available, so which check failed is inferred; not reproduced under artificial load.
