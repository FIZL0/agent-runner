# F815: an idle run starts a parked task again by itself

- `sched.auto_retry(tried, branch)`: when the run is quiet, a tried open task with fewer than PARK_LIMIT parks is
  started again (once per park, keyed by its parked branches); its last ledger reason goes in
  `<notes>/auto-retry.json` and `brief` adds it to the prompt (`auto_retry_line`). One at PARK_LIMIT is blocked on a
  person (`block_parked`) and taken out of `tried`, so the run never sits Stalled on it.
- Person's note mid-task: cap of 3 tries, then Needs you. PARK_LIMIT went 2 -> 3; tests updated (test_sched,
  test_runner, test_tried_why). Docs: FACTORY.md park row, runner.py docstring.
- loop.end: checked on every quiet tick (not only before the idle line), so a block that could not land yet is tried again.
- First version allowed one auto-retry per task per run; replaced after the note.

**Not verified**: a live run with a real failing merge (tests drive auto_retry and the full park/block path in test_runner, not the loop's tick end to end).
