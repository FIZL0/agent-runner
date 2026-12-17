# T157: check B1177 (s! then a run with fewer slots)

Ran the check as an end-to-end test (`test_fewer_slots` in tests/test_stop_now.py): a real run with 2 slots and
a fake agent, stopped with `s!` while T2 and T3 run, then `run 1`. It FAILED on main: B1177's commit only ticked the
plan; no code fix had landed. The resume queued for slot 2 was dropped from `waiting` (`n <= self.slots`) and
`held()` kept slot 2 shut, so the task waited for ever.

Fix (agent_runner/loop.py, loop_after.py): at run start a slot with a queued resume is watched even past the count;
`waiting` keeps it; `held()` lets it resume there. The slot is then, as an adopted extra slot, watched to its end and
never refilled. Chose resuming in its own slot over moving it to a lower slot: the transcript and the branch's
worktree are there, so no move is needed.

With the fix reverted the new check fails ("the next run with 1 slot resumes it"); with it, the suite passes.
tests/test_loop.py passes too.

**Not verified**: the run page's "Waits to resume" wording (B1177's second half) was not looked at; on a live
run of this repo (not done: it would stop other agents' sessions), the test uses real run processes instead.
