# T263: live check of the stuck-merge restart (B1266/T247)

Read the live .runner/run.log of this machine for the B1266 line "made no end: restarting anyway".
- 2026-12-29 18:49: line logged, then the run restarted at once onto 0.154.1 with merges still stuck. Works when a new version is installed.
- 2026-12-27 23:14 to 2026-12-29 15:36: the line logged 1407 times every ~12s for ~40h and no restart happened (changed code on main, no new version). Already filed as B1302 (critical); plan add refused a duplicate.

**Not verified**
- No staged run; the check used the existing live log only. The fix for the failing case is B1302.
