# B1033 watcher tasks committed

- Repro: new test_loop_tick_commits in tests/test_watcher.py failed on main (dirty checkout, task not committed).
- Fix: watcher.loop_tick's queue commits the plan edit like `plan add` (plansync.publish for an external plan, else plan._commit). Test passes.
- The 30-min Needs you item for held merges lives in merge code outside this task's files: filed B1034.

**Not verified**: the external-plan (plansync.publish) path is not exercised by a test; same call the CLI makes.
