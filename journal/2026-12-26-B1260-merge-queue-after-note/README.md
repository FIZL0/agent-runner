# B1260: a finished task stays unmerged across restarts while the weekly cap's STOPPED shows

## What the person saw
In sunbird, B111 logged "finished; in the merge queue (1 of 1)" at 02:13 and never gated. After 3 restarts
(06:40-06:43, each "finished, not merged yet; merging it now", then the weekly-usage STOPPED line) it was still
there at 10:21: sunbird's `.runner/STATE` showed `merge_queue: {"entries": [{"id": "B111", "state": "pending"}]}`.

## Cause (found, not guessed)
The STOPPED state is not the cause: in the run, a usage cap only holds `fill` (new tasks); the queue's gates
run on (B1185). The entry sat `pending` because its plan `after:` field was
`B101a (still broken after T57: … (filed T56)") missed it)`. On the version sunbird runs (0.143.3), I ran on
omarchy-desktop in sunbird with its installed python: `after_ids('B111')` gave that whole text as one id;
`MergeQueue.held('B111')` returned it (never on main), and `to_test()` gave `[]`. So the entry waited for ever,
across restarts. B1257 (in 0.144.1 on) reads an `after:` id without the text in brackets, and this worktree's
`plan.fields` on sunbird's real line gives `['B101a']`, which is on main.

## Check
New `t_after_note_does_not_hold` in tests/test_merge_queue_run.py: a QueueRun entry whose plan line has a
bracketed note after its `after:` id (sunbird's text), the dependency on main; it must gate and land.
- Before (v0.143.3's code, in a temp worktree with this test copied in): FAIL "the entry left the queue",
  state `{'id': 'H1', 'state': 'pending'}`, FAIL "it landed" (got []). The same `pending` as sunbird's STATE.
- After (this branch, main's code): `ok it landed`, the whole suite "all checks passed".

So no code change here: B1257 already fixed the cause; this task adds the queue-level test that would have caught
it. `agent_runner/loop.py` is unchanged: nothing in the loop holds the queue in the STOPPED state.

## Follow-up filed
B1262: sunbird's run stays on 0.143.3 because `auto_upgrade` waits for no merge to run, and the stuck merge
never ends, so the fix never arrives by itself.

**Not verified**: sunbird's own run picking B111 up after an upgrade to a version with B1257 (its run is on
0.143.3 and does not upgrade while B111's merge thread runs, see B1262); I did not restart the person's run.
