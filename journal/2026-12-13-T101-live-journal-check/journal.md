# T101: live check that a slot in agent-lab writes its journal to the external plan clone

Run fresh on today's main (no wip branch reused).

## What I checked
- agent-lab's [plan] repo clone is ~/runs/agent-lab/plan, beside its slots (~/runs/agent-lab/s1…): inside the
  slots folder, so before B1112 the fence refused it (slot1.log of 2026-12-11 shows the denial on
  plan/journal/2026-12-11-F12-…/README.md).
- Live, after B1112: agent-lab task C3 (2026-12-13, harness session 8d942600…) wrote
  ~/runs/agent-lab/plan/journal/2026-12-13-C3-lab-tool/journal.md; plan commit 7fbdfc8 carries it. Its session
  log has no fence denial of its own (the one "outside your worktree" match is quoted old journal text).
- The real hook on agent-lab's real config: `run fence ~/repos/agent-lab ~/runs/agent-lab … 0` with the Write of
  that path and AGENT_RUNNER_TASK=C3 → no deny. Without a task known (idle slot, detached HEAD) → deny, as meant.

## Not verified
none
