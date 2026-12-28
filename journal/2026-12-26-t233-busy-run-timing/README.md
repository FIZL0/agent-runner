# T233: rerun F852's check, a busy run no longer starves timing tests

- Machine: 32 cores, load average 7-14 from other agent slots (a live busy run). `test_runs_cap()` gives 6.
- Ran test_merge_queue_run, test_control, test_settings at once: control and settings passed; merge_queue_run
  failed once: "all three landed, A2 after its repair". The log shows not starvation but an order race: the
  merge threads queued A2 before A1, A1 was tested on A2's stack (BROKEN), failed too, and the fake repair's
  `git rm BROKEN` crashed on A1, which has no BROKEN. Passed alone.
- Fix (test only): the fake repair tolerates a missing BROKEN and commits empty; "landed last" accepts either
  repaired entry, with A2 after A3.
- After: 3 copies of merge_queue_run + control + settings at once, all passed.

**Not verified**: a full gate beside 5 task slots on a real run; only the three named timing suites under the
machine's live load.
