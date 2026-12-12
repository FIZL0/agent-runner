# B1114: the shared branch fails the gate

CI on main (runs up to 3a442f44c, 19:04 UTC) failed one check: `tests/test_home_service.py` "one line: Home's link".
Cause: the test wanted the old ttyd wording "(no terminal tab: ttyd is not installed)" while web_home.py logs
"(ttyd is not installed, so a chat cannot show its session)"; it only shows where ttyd is missing (CI runners).

Reproduced: worktree at 3a442f44c, PATH of /usr/bin symlinks minus ttyd -> the same FAIL, got/want as in the CI log.
Same check on this branch (cdaa08740): passes. The fix had already landed as c80f474bd (B765, "CI: expected ttyd
line"), after the failing CI runs; no code change was needed here.

**Not verified**: a CI run on GitHub after c80f474bd (none had run yet when checked); the runner's merge gate checks it.
