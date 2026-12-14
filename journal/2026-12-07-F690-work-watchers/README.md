# F690 Work view: Goals and Watchers panel

Added `workSideHTML()` (079-home-goal.js): Goals then Watchers (watcherRow rows), each only when it has rows. Work
wraps it with the sections in `.workmain`: a grid on wide screens (panel top right, 320px), stacked on a phone with
the panel on top after the run's card (before the section pills, so it stays visible whatever section is picked).
Test: test_work_side_f690 in tests/test_web_goal.py. Shots at 1280 and 390 of a harness page (all page CSS + the
markup): panel right on wide, on top on phone, no overflow.

Decision: phone places the panel before the jump bar, not inside the Running section, since Work shows one section at a time.

**Not verified**: the live run page with real goals/watchers (shot taken of a harness built from the real CSS, not the served page; no demo project with a watcher at hand).
