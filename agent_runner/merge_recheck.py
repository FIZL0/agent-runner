"""B1332: a task that waited in the queue while main moved on is checked again on the new main before it joins a merge.

`done`'s pre-merge check (done_premerge, F856) tries the work on main as it was when the task finished. When the
task then waits while main gains more than `BEHIND` commits, what it passed on may be long gone: the merge of its
branch with the new main runs the same quick checks again, in a scratch worktree, before it joins a merge stack.
A failure never goes into the stack: `merge.merge` returns it as the task's why, so it goes back to its session.
A conflict is left to the merge's own fix (`fix_ahead`); one pass per (branch tip, main tip) is remembered.
"""
from __future__ import annotations

from pathlib import Path

from agent_runner.config import cfg
from agent_runner.gitops import git

BEHIND = 20  # commits main may gain while a task waits before it is checked again
PASSED: set[tuple[str, str]] = set()  # (task tip, main tip) already checked and passed
SAID = 'fails on the latest main it waited for'


def behind(root: Path, tid: str, branch: str) -> int:
    """How many commits `branch` has that task/<tid> lacks (0 when either is missing)."""
    r = git('rev-list', '--count', f'task/{tid}..{branch}', cwd=root)
    return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else 0


def stale(root: Path, tid: str, branch: str, log=lambda s: None) -> str | None:
    """Why task/<tid> must go back to its session (its checks fail merged with `branch`), else None."""
    if behind(root, tid, branch) <= BEHIND:
        return None
    work = git('rev-parse', '--verify', '-q', f'task/{tid}^{{commit}}', cwd=root).stdout.strip()
    tip = git('rev-parse', '--verify', '-q', f'{branch}^{{commit}}', cwd=root).stdout.strip()
    if not work or not tip or (work, tip) in PASSED:
        return None
    m = git('merge-tree', '--write-tree', work, tip, cwd=root)
    if m.returncode:
        return None  # a conflict: the merge's own fix takes it
    tree = m.stdout.strip().splitlines()[0]
    merged = git('commit-tree', tree, '-p', work, '-p', tip, '-m', f'{tid}: recheck with {branch}', cwd=root).stdout.strip()
    from agent_runner import done_premerge as DP
    log(f'{tid}: {branch} moved by more than {BEHIND} commits while it waited; checking it again on the new {branch}')
    ok, said = DP._try(cfg(root), root, tid, branch, tip, work, merged)
    if ok:
        PASSED.add((work, tip))
        return None
    log(f'{tid}: {SAID}; sent back to its session, not into the merge')
    return f'{tid} {SAID}: {said}'
