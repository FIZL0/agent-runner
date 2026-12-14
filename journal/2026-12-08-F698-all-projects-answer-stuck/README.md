# F698: All projects: answer in place, stuck runs on top

What I did
- `home.py`: each project row carries `options` ({id: [{name, rec}]}, the DECIDEs' buttons: the ask file's
  `options`, else the bracket on the plan line) and `stuck` (why its run is stuck, or ''). Two new Home actions:
  `answer` (`plan confirm ID OPTION`) and `restart` (`stop --force` when up, wait up to 60 s for it to go down, start).
- `050-home.js`: the Needs you card of a project shows the newest question's options; a pick waits QUESTION_HOLD with
  Undo (as chat questions do), then goes through Home's outbox. The Answer link becomes Open beside the options (one
  primary per card). A stuck run gets its own card above the bar, with Restart.
- Stuck means: down (run off, its last STATE still names running tasks and it was not stopping), the main branch
  fails the gate (an open task carrying `red_main.MARK`), or up, idle (`idle` in STATE), not paused/stopping, nothing
  running or merging, with tasks in the queue.
- Tests: `tests/test_home.py` (options, stuck reasons, actions, restart, row), `tests/test_web_home.py`
  (`test_all_projects_answer_stuck_f698`, node driver).
- Screenshots (dark, 390 and 1280, no overflow): phone-dark.png, desk-dark.png here: rendered from the node driver's
  HTML with the page's CSS, not the live Home.

Tried that failed: none worth noting.

**Not verified**
- Answering and Restart against a live Home with real projects: the live Home runs main's code, not this branch.
- Light theme screenshot not taken (brief asked dark only).
- "idle with tasks queued" may show for a run whose queue holds only tasks waiting on others (`after`): STATE says
  idle, the plan's queue still lists them. Accepted; Restart is harmless then.
