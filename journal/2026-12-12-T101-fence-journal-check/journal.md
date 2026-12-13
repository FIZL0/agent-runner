# T101: check B1112 against agent-lab's external plan clone

Redone fresh on today's main (the wip branches failed only on merge conflicts and main's old test_control).

Ran the real `run fence` hook command (arguments as slots.fence_hooks builds them) from agent-lab slot s5 (branch task/B7), with AGENT_RUNNER_WORKTREE=/home/rycs/runs/agent-lab/s5 and AGENT_RUNNER_TASK=B7. agent-lab's journal is the external plan clone `/home/rycs/runs/agent-lab/plan/journal`.

- Write to `plan/journal/2026-12-12-B7-check/journal.md`: allowed.
- Write to another task's journal (`2026-12-11-T9-journal-write`): denied.
- Write to `plan/TODO.md`: denied.

Tried first without overriding the environment: denied everything, because my own slot's AGENT_RUNNER_WORKTREE (agent-runner/s1) leaked in. That is the test setup, not a bug: a real agent-lab slot has its own.

No code change needed; nothing written in agent-lab (the hook only decides).

**Not verified**: a full live Claude session in an agent-lab slot writing its journal; the hook it calls was run with the same arguments and environment instead, which is the whole decision path. Starting a session in another project's slot would take that slot from its own run.
