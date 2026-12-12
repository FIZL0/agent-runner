# T101: check B1112 against agent-lab's external plan clone

Ran the real `run fence` hook command (as slots.fence_hooks builds it) from agent-lab slot s5 (branch task/B7), with agent-lab's config, whose journal is `/home/rycs/runs/agent-lab/plan/journal` (the external plan clone).

- Write to `plan/journal/2026-12-12-B7-check/journal.md`: allowed (with AGENT_RUNNER_TASK=B7, and without it: task read from the branch).
- Write to another task's journal (`2026-12-11-T9-journal-write`): denied.
- Write to `plan/TODO.md`: denied.

No code change needed. No file was written in agent-lab (the hook only decides).

**Not verified**: a full live Claude session in an agent-lab slot actually writing its journal; the hook it would call was run with the exact arguments and environment instead, which is the whole decision path.
