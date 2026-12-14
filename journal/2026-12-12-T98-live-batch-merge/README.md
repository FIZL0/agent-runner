# T98 Check F766 on a live batch merge

- The run that is up serves the page from before F766 (its HTML has no `mergeGroupHTML`; screenshot of
  http://192.168.0.8:8770/p/agent-runner/#status showed a flat Finishing up list). So the live page itself cannot show
  F766 until the run restarts (c253 asks for that already); I did not restart it.
- Instead `live_rows.py` runs this branch's `merge_rows` on the live run's STATE and run.log (read only), during a
  real batch merge (B1111, F750, F773, F776, F777, T82, T91, T94, T97).
- Found two bugs: after the batch led by F766 was split ("F766 again alone") and F766 landed, its riders still said
  "Merging together with F766" and were keyed to it; the new batch ("T91: reusing the merge already built and gated …
  with …") was not read. Also tasks that "wait for T82 to merge first" were not counted as waiters.
- Fixed in `merge_rows.py` (`rides()`, `REUSES`, `ENDS`, wider `AFTER`), tests in test_web_status_view.py.
- `live_shot.py` draws the Status view (node, the real page CSS) from the live rows: status-live-390.png: one framed
  group of 9, four waiters after it, no overflow.

**Not verified**: the real served run page with this code: the up run serves old code and restarting it would stop
the merge in progress (person's call, c253). Titles are blank in the shot (the script passes no titles).
