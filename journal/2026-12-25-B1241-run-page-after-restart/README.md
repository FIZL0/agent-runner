# B1241: run page keeps 'Not up' after a forced stop and restart

## What the person saw
2026-12-25 19:01-19:02: after `stop --force` and a start, the run page said 'Not up' / 'The run is not running' and
"Lost the run page's connection", also after a refresh, while `status` said 'run up: 5 slots'.

## What the log shows (.runner/run.log of this repo)
- 19:01:07 stop --force; the page is handed to the page-only process (correctly 'Not up' from then).
- 19:01:30 run started; the page-only process ends; 19:01:31 the run serves its page and starts merging 17 tasks at once.
So the server side had the new run's page from 19:01:31; the page stayed on 'Not up' after that.

## Reproduce
- Live, on the demo project (`journal/.../poll.py`, `watch.mjs`: headless Chromium over CDP, the pill every second,
  reloads at +30 s and +50 s): stop --force then start on an idle demo run. The page went Not up -> '0/3 working' within
  ~3 s of the start. Not reproduced there: an idle run builds its first snapshot fast.
- Cold snapshot build time on this repo now (`snaptime.py`, load average 18): 3.2 s, 2.5 s. At 19:01:31 the run had
  just started 17 merge gates, so its first snapshot took much longer; a fresh events stream says nothing until that
  first snapshot is built (`Snapshots.get` blocks the first one), so the page kept its old 'Not up' and the lost bar.
- After a refresh the page draws the kept snapshot first (F150 `snapKept`), and that kept `up: false` and
  `run.state: 'Not up'`: so the refresh showed 'Not up' again until the slow first snapshot came.

The check, tests/test_web_run_state.py, on main (before the fix):
```
  FAIL a kept snapshot leaves out whether the run was up: it may be old
  FAIL the events stream says something within seconds, before the full snapshot is built
         8.2 s
```
(the second test makes the first full snapshot take 8 s, as a run under merge load does). After the fix: all checks passed.

## Fix
- `snapKept` (page/090-live.logic.js) leaves `up` and `run` out: a refresh shows no state pill until a live answer,
  never an old 'Not up'.
- A fresh events stream first sends a glance (`web_snapshot.run_glance`: up, and the state pill from STATE) when no
  snapshot is built yet, then the full snapshot as before. Only for the real run snapshot (`snap is run_snapshot`).

The brief's file list named page/076-status.js; the cause was not there, so it is unchanged.

## Not verified
- The person's exact case (a run starting beside 17 merges) live in a browser: the idle demo does not show the bug, and
  loading this machine with 17 gates just to show it was not done. The test simulates the slow first snapshot instead.
