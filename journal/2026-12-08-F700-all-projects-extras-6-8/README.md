# F700 All projects extras 6-8

Did:
- '+ Task' on the Needs you heading opens a form: project picker, kind (Feature, Bug, Docs, Cleanup, Tests, Research),
  words; Add sends Home's new 'task' action (`plan add KIND TEXT`) through Home's outbox.
- 'Release ready' on a project card when its first open task is a release (V): a release waits for everything ahead,
  so that is when it can start. Its button ('Release') starts the run when off, or Go on when paused; a run going
  starts it by itself, so no button then.
- Snooze on a project's Needs you card: off the list (and its count off the total) for 24 h, kept in Home's registry
  (`snoozed`: key -> until); a 'snoozed until tomorrow' row with Wake brings it back.
- Tests: tests/test_web_home.py test_all_projects_extras_f700 (node driver), tests/test_home.py F700 block.
- Screenshots (390/1280 dark, 390 light, no overflow) from the node driver's HTML with the page CSS.

Tried that failed: my first `document.addEventListener('input',` line broke the F175a give test, whose driver takes the
first such line from the page; the listener now registers through a loop.

**Not verified**
- Live Home end to end (a real `plan add` through /act, a real snooze across a Home restart): no Home from this
  worktree is serving; the server parts are unit-tested.
