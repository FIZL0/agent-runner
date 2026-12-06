# F657 Force stop on the Run card

- The `stop_now` control (`run stop --force`, existing, with its confirm) now shows on the Run card beside Stop, labelled Force stop; while stopping it reads "Force stop now" beside Take the stop back.
- The Run card now draws the in-place confirm for a card control (before, a confirm-needing card button set S.sure but the card drew no question).
- No web.py/cmds.py change was needed: the server path for stop --force already exists.
- test_windows_posix_scan fails on pause_hold.py, which came with B1001, not this task.

**Not verified**: the live check (tasks working, Force stop ends agents within seconds, nothing merges) was not run here: it would stop a real run on this machine shared with other agents. The kill path itself is the existing `stop --force`, covered by its tests.

- Reopened after B1001 landed: the card still offers Force stop when paused. The gate failed on pause_hold.py's unguarded os.killpg (from B1001); guarded it with os.name so the gate passes.

Next: none.
