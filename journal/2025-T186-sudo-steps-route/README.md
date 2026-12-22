# T186: POST /sudo-steps over HTTP, no password left behind

Added tests/test_sudo_steps_route.py: starts the run app server on a fake project, a stand-in `sudo` on PATH,
posts right/wrong passwords, a failing step, a plain-http and a cross-origin request; checks answers, masking,
server stdout/stderr and every file under the project and its notes for the password.

Failed first: the stand-in sudo script (which holds the password) sat in the searched folder; moved to its own temp dir.

**Not verified**: logs written outside the temp project (none expected: notes resolve under the fake repo).
