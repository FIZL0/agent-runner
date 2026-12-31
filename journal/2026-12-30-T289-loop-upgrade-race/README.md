# T289: test_loop_upgrade robust under load

The gate log of F870a's failure was not kept, and 40 parallel copies of the suite all passed, so I looked for the race.
Found it: the live part merges N1 then C1 (critical fix of a red main) from two threads. If the merge queue's
driver ticks before C1 is queued, N1's gate runs on red main, fails, and N1 is parked as wip/N1, so
"the other task landed on the green main" fails. Reproduced by sleeping 8s between the two merge_in calls.

Fix: the test holds QueueRun.tick (a no-op) until both tasks are in the queue, then lets it run. With the 8s sleep
put back as a probe the suite passes (C1 ordered 1 of 2, both land); without it, it passes too.

**Not verified**: the exact F870a failure output (not kept in .runner/gates or flakes.jsonl); this race is the one
reproducible cause found.
