# F790: a gate failing on main no longer parks every merge

- The merge queue (merge_run, on by default) sent every failed gate straight to a repair session or gave up,
  with no look at main: the red_main/B1003 and `tested` base checks only live on the old merge path. So a
  test broken on main parked every task (opentennis, 2026-12-14).
- New `agent_runner/red_queue.py`: on a failed queue gate, the failing tests (`[run] failures` + `retest`, else
  the whole `test` with failing lines compared) run on main alone. Red there too: one critical B task filed on
  main's plan (deduped by test name; no names: red_main's file_fix), a web push, the entry waits for the fix to
  close and goes back in the queue. Runs before the repair_merges check, so it holds even with repairs off.
- The repair worktree is now used by one repair thread at a time (REPAIR_DIR lock); before, two could race.
- loop._finish: on parking, `carry_filed` copies open tasks the branch added to its plan onto main's plan
  (new id, "filed as X on task/T, parked").
- tests/test_red_queue.py: fixture repo with a red main and two tasks: one fix filed, nothing parked, both land.

Tried/failed: nothing notable. (I edited merge_run.py once via a python heredoc; against the rules, noted.)

**Not verified**
- On a real project (opentennis): not run there; the fixture test stands in.
- A carried task re-appears twice if the parked wip/ branch is later restarted and merged with its own copy of the
  line (plan merge may keep both). Not tested.
