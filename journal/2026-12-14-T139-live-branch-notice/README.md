# T139: see F773's main-has-moved notice on the live run page

- F773 landed on main 2026-12-14 15:46 (agent_runner/page/146-lanes.js).
- The live run page (.runner/web.url, port 33177) is served by pid 1510639, started 2026-12-12 11:17,
  before F773 landed. Its page holds none of F773's code (no `lanebring`, `branch-notice`, `LN.busy`).
- So the notice cannot be seen live until the run restarts on current main. Restarting the person's
  run is not this task's call (other slots run under it), so blocked for the person to restart it.

**Not verified**: the notice on the live page (live server predates F773); no code changed.

## Reopened: checked on the live page

- The run had restarted itself (.runner/web.url now port 33277); the live page holds F773's code (`branch-notice`, `lanebring`).
- No lane branch existed, so nothing to show. Made a throwaway local branch `lane/t139-check` at main~3, waited out
  the 30 s cache, took `run shot` of the live page's Work view (click `[data-view="plan"]`, wait `.branch-notice`)
  at 390 and 1280: the "Branch t139-check · 3" section shows "main has moved: 3 commits not on this branch yet.",
  the 3 commits, and Bring in one / Pick commits / Bring in all. Shots in .runner/asks/T139/live-{390,1280}.png.
  Then deleted the branch. No button was pressed (it would file a task).
- At 390 the shot tool reports a `button.chip` past the edge: that is the Work view's filter-chip row, a sideways
  scroll strip by design, not the notice.

**Not verified**: the bring-in buttons on the live page (pressing one files a real task in the person's plan).
