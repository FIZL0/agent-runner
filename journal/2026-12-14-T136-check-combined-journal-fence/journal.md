# T136: check B1127's fence on agent-lab

Ran the real PreToolUse hook (`./run fence`) against agent-lab's real config (`[plan] repo` set; journal resolves to
/home/rycs/runs/agent-lab/plan/journal) with the env a combined session gets (AGENT_RUNNER_TASK=F1,
AGENT_RUNNER_TASKS=T2, worktree = an agent-lab slot worktree). Write calls:
- plan/journal/2026-12-14-F1-a/journal.md: allowed (own task)
- plan/journal/2026-12-14-T2-b/journal.md: allowed (partner)
- plan/journal/2026-12-14-T3-c/journal.md: denied (other task)

Sessions get no AGENT_RUNNER_TASK; the hook then reads the task from the worktree's task/<ID> branch (task_here). No code change.

**Not verified**: a real live Claude Code combined session on agent-lab (none was running; starting one would take
real work from agent-lab's queue). The hook was driven exactly as Claude Code calls it instead.
