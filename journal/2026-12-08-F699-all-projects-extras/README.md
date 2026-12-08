# F699 All projects extras 3-5

Did:
- `agent_runner/home_extras.py` (new): week usage from the kept reading (no fetch), `pause_due`/`pause_all_check`
  (Pause all at 90%, once per week window, kept as `paused_week` so a run resumed by hand stays on), `today_said`
  (landed and failed today from events.jsonl: parked, no commits, left count as failed), `set_pin`.
- `home.py`: registry keys `pinned`, `pause_all_at`, `paused_week`; `change_registry`; each row gets `today`;
  `/projects` adds `usage`, `pause_all_at`, `pause_at`, `pinned` and runs the pause check; POST `/pin`, `/pause-at`.
- `050-home.js`: week meter + switch in the bar card, `todayHTML`, pins (pin button on project cards, Pinned section),
  quiet projects folded under Others. CSS in 030-home.css (small, F699 rule). Rule in docs/style/parts.md.
- Tests: test_home.py (F699 block), test_web_home.py `test_all_projects_extras_f699`.
- Screenshots (dark, 390 and 1280, no overflow): phone-dark.png, desk-dark.png, rendered from the node driver's
  HTML with the page's CSS (project cards are stubs there, as in F698's shots).

Tried that failed: importing FACTS_TAIL from ui_model_snapshot in home_extras hit a circular import; own constant.

**Not verified**
- The pause check runs when a page polls `/projects` (no background loop of its own); with no Home page open, the
  runs' own `weekly_max` (90 by default) still holds new tasks. Not tested live against a real usage reading.
- `/pin` and `/pause-at` through a signed-in device (passkeys.device_may) not checked; may be refused there.
- Light theme not shot (brief asked dark).

Review: fixed: a failed pause no longer marks the week (retried next look); today's list is cached per project
until its files change. Kept: the bar card shows with no run up when a usage reading exists (the week is worth
seeing then); "old" read as "nothing today" (rows carry no last-activity date); signed-in devices cannot POST
/pin or /pause-at (as with /act: machine-wide settings).
