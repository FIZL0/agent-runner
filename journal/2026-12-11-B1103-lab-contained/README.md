# B1103: the lab is contained

## Before (main's tools/lab.py, lab on port 8917)
- POST /speech/install answered `{"ok": true, "engine": "kokoro", "running": true, "started": true}`: the lab started a
  real speech install. POST /queue and /device-settings reached the real handlers (refused only for their bodies).
- `homeBase('/p/agent-runner/lab/x/', false)` (the lab opened through Runner Home's /p/<project>/lab/x/) is `/`: the
  page's All projects, Home and project links went to the real Runner Home.

## What I did
- tools/lab.py serves the page itself with its `HB`/`HKEY` line swapped for one that points at the lab's own `/home/`
  (worked out from the browser's address, so it holds on the lab's own port and under a run page's /lab/x/).
- `/home/` is the page as Runner Home's page; `/home/projects` lists the fixture's project and two made-up ones;
  `/home/p/KEY/...` is the run page again, the rest of the path handled as at `/`.
- Every POST gets `{"ok": true, "out": "The lab ran nothing for …"}`, its body read and dropped. GETs other than the
  page, /snapshot, /events, /sw.js, the icons and manifest, /goals and the session terminals (/t/) get
  `{"ok": false, "out": "The lab has no …"}`, so nothing reads or starts real state.
- tests/test_lab.py: the injected HB evaluated in node at `/` and at `/p/agent-runner/lab/x/` is under the lab;
  /home/projects, /home/p/greeter/, /home/ served; a POST of each route (/act plan_add, /give, /queue, /upload, …)
  gets the lab's answer and git status, plan/ and .runner/ files (mtimes) stay the same.

## Tried that failed
- `run shot` of /home/ showed "Could not reach Runner Home: no connection" even after the fix; plain headless chromium
  of the same URL shows the projects (after-lab-home-390.png). First it was a real bug (my made-up rows lacked
  `today.landed/failed`, found by logging the page's console), after that `run shot` still showed it: its browser
  seems to not let later requests through. Used chromium directly.

## Not verified
- Tapping All projects by hand in the frame (a click): checked by the HB value in node and the served Home page instead.
