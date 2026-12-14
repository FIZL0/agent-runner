# B1127 fence: a task's journal in the plan clone

- The earlier attempt (wip/B1127) kept only its plan/CHANGELOG lines; its code never landed.
- The single-task case (a slot writing its own `<plan clone>/journal/<date>-<ID>-*/`) was already fixed by
  B1112 (`tools.own_journal`, `cfg(ROOT).journal` follows the external plan); its test covers allowed/refused.
- What was still refused: a combined session (lead + partner tasks) writing a partner's journal folder.
- Before (main code, new test in test_git_fence, hook subprocess): `FAIL B1127: the hook lets a combined session
  write its partner's journal` — got a deny "... /journal/2026-12-11-T2-mate/journal.md is outside your worktree".
- Fix: `slots.start` sets `AGENT_RUNNER_TASKS=<lead>,<partners>` for a combined session; the hook adds those ids
  and `own_journal` accepts any of them. A third task's folder and a lone session writing another's stay denied.
- After: tests/test_runner.py all ok (exit 0). First run after the fix tripped the 1500-line cap on slots.py;
  the env line was kept to one line.

**Not verified**: a live agent-lab combined session writing into the real plan clone (only the hook subprocess
test ran; no agent-lab run here to start one).

## Retry (after B1148)
- wip/B1127-3's merge kept conflicting in tests/test_runner.py; the new checks moved to tests/test_fence_journal.py
  (own_journal: own folder allowed, another task's and the plan clone refused, a partner's allowed, a third refused).
- On main's tools.py, "a combined session writes its partner's journal" fails (own_journal(..., 'T1,T2') is False); passes after.
