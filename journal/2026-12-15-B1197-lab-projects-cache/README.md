# B1197 Overview shows the lab's example projects

Cause: the page keeps the last projects list in localStorage under `ar-projects` (050-home.js, `projectsKept`),
drawn before the fetch answers. The lab's page is proxied on the same origin under `/lab/x/` and writes its example
projects (busy, quiet, ...) under the same key, so the real overview drew them on return (and kept them if the fetch
failed). The registry itself was not the cause: `~/.config/agent-runner/home.json` holds no lab projects (the lab's
make_example already uses a temporary HOME). Its /tmp demo entries come from other demo runs, not this bug.

Before (main): `python3 tests/test_lab_cache.py` -> `FAIL: the lab page keeps its projects under the real key: {'ar-projects'}`
After: `ok: the lab keeps its own projects list`. The key gets `:lab` on any path with `/lab/x/`.
Files differ from the brief's (home.py/demo.py): the fix is in the page JS; no server change needed.

**Not verified**: a browser walk (open lab, go back) by hand; the test checks the key the page computes in node.
