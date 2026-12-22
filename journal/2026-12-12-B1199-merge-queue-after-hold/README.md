# B1199: merge queue holds an entry whose --after task is not on main

Repro (before): new checks in tests/test_merge_queue.py run against main's merge_queue.py
(/tmp copy) fail: `MergeQueue(on_main=...)` does not exist, and a queue with F600b (after F600a,
which is not on main) hands F600b straight to a gate (`to_test` -> [('F600b', ())]), as in iFizBox.
After: all 27 checks pass.

Fix: Entry gets `after`; MergeQueue takes `on_main(tid)`. An entry is held (not tested, not in
others' stacks, skipped when landing) while an after id is neither landed, on main (a commit of its
own, via no_commits.landed), nor an unheld entry ahead of it. merge_run passes the plan's `after:`
ids (explicit ids only; `all`/`all above` left out) and the on-main check. Touched merge_run.py
too (small) since the queue core alone changes nothing in the run.

**Not verified**: a live run with a real ticked-but-unlanded dependency (needs such a state on a
real project); covered by the unit checks only. A held entry whose dependency never lands stays
held in the queue for ever (by design: it waits; it shows in the queue).
