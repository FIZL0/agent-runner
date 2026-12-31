# B1360: waste watcher left a headless browser's profile

Cause: Chromium rewrites /proc/PID/cmdline as one string with spaces for NULs. DATA_DIR (`[^\0]+`) then took
`…/prof-xa36OD --no-first-run …` as the profile, a path that does not exist, so rmtree (ignore_errors) removed nothing.

Why F908's check missed it: its fake browser had a normal NUL-separated argv, so the regex stopped at the NUL.

Before (main's code, new test with a real process started via `bash exec -a "chrome --headless --user-data-dir=… --no-first-run"`):
`'profile': '/tmp/waste-…/prof-xa36OD --no-first-run'` → FAIL a browser with a rewritten command line names its profile;
FAIL the rewritten browser's profile is gone too.

Fix: when the captured path has spaces and is not a folder, take the longest space-split prefix that is an existing folder
(still only under a temp root). After: tests/test_waste.py all passed.

**Not verified**: not rerun against a real Chromium on omarchy-desktop; the test writes the command line the same way.
