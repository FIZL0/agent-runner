# F696 Work page dashboard (concept K47, option A)

Did: every Work section is drawn (`.workpart`, unpicked `.workoff` hidden on a phone, so the pills and swipes work as
before); at >=760px all sections show and the pills hide; at >=1100px the column widens to 1440px: slim run bar
(`.workbar`, run card + usage in one row), Running+Up next | Goals (with "n of m done" from landed tasks) | Watchers,
then a row of Done, Needs you, On hold, Scheduled. Lists there (`workList()`): 5 rows, Show all -> 15 in place, then
the full list with a search that filters in place. Folds are kept in localStorage (`workOpen`); Needs you starts open
and is only folded by the person. B1036's `workNextUnder` is gone: showing every section covers it.

Tried/failed: first gate run failed: my `document.addEventListener('input'/'click'` lines were picked up by other suites' page slicers (they take the first such line), so mine listen on window; and Done/On hold open by default drew parked parts twice (test_web_plan_parts), so they stay folded by default as before (Needs you open).
Mistake: I first ran `run done` with the main checkout as cwd; it ticked F696 on main (f6967649). Reverted there with `git revert` (d5da1eef), both unpushed; reported as leftover.

Decisions: Up next keeps all its rows (it is the drag-to-reorder list; hiding rows would break moves). Done's full
list replaces the "Show all done" link. Goal progress counts a goal's tasks that are in the landed list.

Checks: test_web_work (new node test for 5/15/all+search), shared, swipe, upnext, width, goal, scheduled pass;
screenshots at 1440 and 375 looked at (a missing gap in the phone run bar fixed).

**Not verified**: dark theme look of the wide dashboard (shots were light only); goal progress bar with real goals
(fixture had none, goals come from a separate fetch).
