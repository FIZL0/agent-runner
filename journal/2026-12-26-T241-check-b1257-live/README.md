# T241: run B1257's skipped check (sunbird B111 queue entry lands)

- sunbird (ssh omarchy-desktop) B111 is no longer in the merge queue: it was reopened (unticked in plan/TODO.md) by a runner-taken DECIDE answer, so there is no live queue entry left to watch land.
- Ran the fixed parser on sunbird's real B111 line: `plan.fields(line)["after"]` now gives `'B101a'` (before B1257 it was the whole text), so a future entry would wait on B101a only, which is on main.

**Not verified**: the live entry landing itself; the entry no longer exists (task reopened by the person's/runner's answer).
