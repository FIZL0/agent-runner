# F808 Wait for… on every queued row

- waitMay (072-plan-menu.js) no longer needs a release in waits/next, nor menu items, nor rejects blocked/tool rows.
  Hidden only for: no id, removed, restoring after Undo, started/under_way/running, parked, a release releasing or
  blocked (on a person), a [~] row in state 'blocked' (state 'blocked' only happens when no task it waits on is open,
  so that is a row on a person). A [~] row waiting on tasks (state 'after') or on an until check ('tool') has it.
- rowMenu draws the dots when the row has no menu items but can have Wait for….
- Tests: new tests/test_plan_menu.py (held release, release waiting on tasks, queued release, task blocked by --after;
  saving sends set_waits). test_web_plan_wait's "started meanwhile" now marks the row running (menu=[] alone no longer
  means started); test_web_plan's release fixture got a state and an I stub.
- Failed on the way: waitMay first called waitNow, which test_web_plan's node driver does not slice in.

**Not verified**: the server side for a held release with set_waits was not exercised end to end (plan_wait.why_not
already accepts it); no screenshot of the live run page.
