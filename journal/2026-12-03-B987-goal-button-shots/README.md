# B987 Goal button on Runner Home: screenshot check

Result: no layout or docs/STYLE.md break found at 390px or 1280px, light or dark. No code change.
reproduced: no (there was no reported bug, only F606b's skipped check; the check now ran and found nothing).
Next: B993, make `run shot` work on a live run page.

## What I did
- `serve_goals.py`: serves a run page on a temp project with two open goals (one paused, one long goal text,
  one long task title), port printed.
- `run shot` on that page hung: chromium with `--virtual-time-budget` never ends while the page holds `/events`
  open, killed at 120 s, no file. Plain chromium `--screenshot --timeout=N` ignored the timeout and caught the
  page at first paint (cards mid-fade, once the Goals card missing). Filed B993.
- `cdp_shot.mjs`: node script over the DevTools protocol: loads the page, waits 5 s, answers the access sheet,
  taps + Goal, screenshots, and lists any goal element past the right edge.
- Shots (+ Goal box open, goals list under it): home-goals-{390,1280}-{light,dark}.png. All: scrollWidth ==
  window width, no element past the edge, long task title ends in an ellipsis, dark colours right.
- Once (first load of a fresh project, 390 light) the goals list was not drawn after 6.5 s; two reruns drew it.
  Not chased: probably the first `/goals` read during the access-choice first load; GL_MS (30 s) reads again.

## Not verified
- A real phone: headless Chromium with mobile emulation only.
- The one missing goals list on first load above (not reproduced again).
