# B1043 Work page: one column at every width

Brief changed mid-task: drop the two-pane/three-column layout entirely.

- Removed the 079-home-goal.css @container 760px grid and the 040-plan.css 1100px .workmain/.workside/.workrail grid (and 079's `.workmain{display:block}`, which loaded later and overrode the new rule).
- `.workmain` is now a flex column capped at 900px; the side/rail/secs boxes are `display:contents`; sections ordered by `order`: Running, Needs you, Up next, Done, On hold, Scheduled, Goals, Watchers. No JS change needed (HTML kept; tests check its structure).
- New tests/test_web_work_layout.py: headless Chromium at 390/820/1280/1440: no grid, side/rail boxes are `contents`, every section same left and width, order.
- Reproduced: on main's CSS the test fails (820px: lefts [276,484], widths [192,320]; 1280: three lefts). After: passes. Shot after-1280.png.
- Tripped: a `.workmain .workjump{order:0}` rule broke test_web_work's regex on `.workjump{`; dropped it (order 0 is default).
- Phone keeps its pill picking one section; the rail sections (Needs you, Done, On hold) still show under it as before.

**Not verified**: lab busy fixture shot (lab page wraps the app in a phone iframe via `run shot`; used the test's own headless shots at the four widths instead). Goals/Watchers order not exercised (the test snapshot has none).
