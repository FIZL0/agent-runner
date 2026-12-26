# B1240 post-release check honours the project's release rules

Added `[run] release_check` (exit 0 released, 75 not yet, other failed with output as log, `{since}` epoch),
run in the main checkout by check_releases in place of gh_release. With it unset, gh_release now returns 'none'
(file nothing, log why) when gh cannot see the repo (Could not resolve / HTTP 404) or the repo has no release
and no workflow run (the comeover case after the correction). The fix task text now carries the last output line
when no line says "error".

Before (main code, new test_release_check): before.txt — IndexError: the exit-1 release_check filed nothing
(gh was used, no fix task with the output). After: after.txt, all checks passed.

**Not verified**: a real run against comeover's private repo (needs that project's runner); covered by stubbed gh answers.
fails on main: python3 tests/test_task_outcome.py (test_release_check) raised IndexError, a release_check exiting 1 filed no fix task.
