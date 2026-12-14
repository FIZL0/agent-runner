# T139: see F773's main-has-moved notice on the live run page

- F773 landed on main 2026-12-14 15:46 (agent_runner/page/146-lanes.js).
- The live run page (.runner/web.url, port 33177) is served by pid 1510639, started 2026-12-12 11:17,
  before F773 landed. Its page holds none of F773's code (no `lanebring`, `branch-notice`, `LN.busy`).
- So the notice cannot be seen live until the run restarts on current main. Restarting the person's
  run is not this task's call (other slots run under it), so blocked for the person to restart it.

**Not verified**: the notice on the live page (live server predates F773); no code changed.
