# B1126: merge fails the runner can still fix should not ask the person

## Why B1087's check missed it
B1087 (dropped, overtaken by B1088) checked a merge held "until T lands" across a restart: the release/after
path. F767g's fails came through the merge queue (`[run] merge_queue`, F767d), where:
- a failed gate goes straight to `merge_run._queue_repair`, never through `red_main.check`/`red_main.hold`
  (`merge_tries` skips `red_main.hold` when the queue is on), so a test already broken on main went to a
  repair session, which committed nothing, and the task parked;
- a conflict (fix session that committed nothing, or a repair merge that conflicts) parked as wip/<ID>, and
  every park counts toward PARK_LIMIT (2), after which a person is asked.

## Reproduced (before the fix)
New `test_fixable_fails` in tests/test_merge.py, run against main's wiring (helpers present, not called):
```
  FAIL a gate failing as main fails alone: queued again once the fix landed
         got [('give_up', 'its gate failed: FAILED tests/test_x.py; no repair: the repair session committed nothing')]
  FAIL and no repair session was spent on it
  FAIL a conflict the repair cannot merge: its why says it starts again fresh
  FAIL that park is forgiven
  FAIL and does not count toward asking a person
```

## Fix
- New module `agent_runner/merge_fixable.py` (merge.py was at its 1500-line limit, test_runner checks it):
  - `red_wait`: in a queue repair, when the gate's failing lines are all failing on main alone, file the
    critical fix (once) and wait until it is no longer open, then requeue: no repair, no park.
  - `conflict_redo`: a first conflict's why gets the FRESH prefix (remembered in notes/fresh-redo.json);
    `fresh_park` (called by loop after parking) forgives that park, so the next attempt starts fresh on
    current main (it already does; the brief points it at wip/<ID>) and nobody is asked. A second conflict
    counts as before, so a fresh redo that still fails does ask.
- Wired in merge_run (`tries`, `_queue_repair`), merge.merge_tries, loop._finish.
- test_runner's T6 ledger regex now allows the FRESH prefix.

## After
test_merge.py, test_merge_queue_run.py, test_merge_queue.py, test_loop.py, test_runner.py all pass.

## Not verified
- A live run with a real red main and a real conflict: covered by the tests with stubbed gate/repair only.

## Second attempt (rebase)
The first attempt (wip/B1126) did not land: its CHANGELOG/plan lines conflicted with main. Cherry-picked the code onto current main, dropped the plan/CHANGELOG edits (done writes them); test_merge, test_merge_queue_run, test_merge_queue, test_loop, test_runner pass again.

## Third attempt
wip/B1126-2 conflicted only on CHANGELOG.md; after B1148 it merges as union. Took the code files onto current main again and reran the suites.

## Fourth attempt (onto main with F790)
Main now has F790's `red_queue` (in `_queue_repair`): a gate failing only as the shared branch fails alone
already waits for its fix there. So `red_wait` was dropped (duplicate); the test's first half now stubs
`red_queue.check`/`wait_fix` and checks no repair and a requeue. The conflict half (`conflict_redo`,
`fresh_park`) is kept, wired into `merge_run._repair_in`, `merge_run.tries`, `merge.merge_tries`, `loop._finish`.
Before (on main, from the first attempt above): the conflict checks FAIL ("its why says it starts again
fresh", "that park is forgiven", "does not count toward asking a person"). After: test_merge, test_merge_queue_run,
test_merge_queue, test_loop, test_runner, test_red_queue all pass.
