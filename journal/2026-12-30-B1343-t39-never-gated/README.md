# B1343: agent-lab T39 never gets a gate (still broken after B1263)

## Before: what the live run shows (2026-12-30 23:13)
- `~/repos/agent-lab/.runner/STATE`: `"version": "0.143.3"`, `"latest": "0.154.3"`,
  `merge_queue.entries = [T39 pending, F51 testing]`, `merging: [F51, T39]`. The run process (pid since
  Dec 15, re-exec'd in place on each restart) is still on 0.143.3.
- run.log: `23:06:32 upgraded to 0.155.0; the run restarts on it`, then F50 queued "2 of 2" and landed past T39.
  No restart followed: the STATE written minutes later still says version 0.143.3.

## Cause
T39 has `after: T27`; T27 is ticked with no commits of its own on main and no task branch. In 0.143.3 the
queue holds T39 for ever on T27 (the B1263 bug). 0.143.3's restart (`loop_upgrade`, checked with
`git show v0.143.3:agent_runner/loop_upgrade.py`) waits until `run.merging` is empty, and T39's merge thread
never ends, so the run can never restart onto the code that fixes it. B1263's fix (`_never_coming`,
v0.149) and B1266's escape (`restart_stuck`, a stuck merge no longer holds the restart, v0.149) are both
installed, but the process never loads them. "the run restarts on it" was the upgrade's log line, not a restart.

## Why B1263's check missed it
Its check was a unit test of the new queue code, which is right (it passes, and the same live state run
through the current `QueueRun` gates T39 at once: `[('T39', ())]`). It never checked that the agent-lab run
itself was on the new version; the one run that showed the bug is the one run the fix cannot reach.

## Done
- tests/test_merge_queue_run.py `t_held_head_gated_before_later`: an entry at the head whose after: task has
  no branch is gated on the first tick beside the later ones, and lands first. Passes on main too: the
  code bug is already fixed; this pins the task's asked-for check.
- No queue code change: current code already handles it.

## What a person must do
Stop the agent-lab run and start it again (a real stop, not the upgrade's in-place restart). I did not
stop it: it is the person's run, not a process I started. On 0.155.0, T39 is merged again at start and
`_never_coming` lets it through.

## Not verified
- T39 gating and landing in the live agent-lab run: needs that run restarted (above).

## After (2027-01-01 01:33)
The person's "restarted at 09:01" was not the agent-lab run: its run.pid still held pid 4139019 (started
Dec 15), STATE still said 0.143.3 with T39 pending. With their go-ahead to stop and start it, I ran
`agent-runner stop --force` then `agent-runner` in ~/repos/agent-lab. It came up on 0.169.0 and its log shows
`01:33:18 T39: merged, ticked`, `01:33:22 T39: pushed main -> origin` under a minute after start; the merge
queue is now empty. Check met. Not verified: none.
