"""B967: a finished take branch left unmerged: its task is ticked, no worktree holds task/<ID>, and the branch is
still ahead of the shared branch. `slots.unmerged` hands it to the run's merge, `take ID --merge` merges it with no
worktree, and the dry run names it when it holds another task's files."""

from __future__ import annotations

from agent_runner import plan_guard, plansync
from agent_runner.sched import ahead


def ticked(c, tid: str) -> bool:
    """`tid` is ticked: `done` left its tick for the runner, or the plan shows it done."""
    return (plansync.ticks(c) / tid).exists() or plan_guard.ticked(tid, c.todo, c.plan_dir / 'DONE.md')


def stranded(c, branch: str, held: set[str], open_ids: set[str]) -> list[str]:
    """The ids whose task/<ID> is ahead of `branch`, held by no worktree (`held`: branch names), not open, and
    ticked: finished by hand and never merged."""
    return [t for t in ahead(branch) if f'task/{t}' not in held and t not in open_ids and ticked(c, t)]


def hint(tid: str, command: str) -> str:
    """What the dry run adds to a task held by a stranded one."""
    return f'{tid} is finished but not merged: the run merges it, or `{command} take {tid} --merge`'
