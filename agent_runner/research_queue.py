"""F744: research whose diff reaches beyond its findings, with [run] approve off: its findings land and the rest is
queued as its own task (kept on wip/<ID>), instead of the Ship these changes? card (`merge.research_held`)."""
from __future__ import annotations

import os
import tempfile
from contextlib import ExitStack
from pathlib import Path

from agent_runner import plan as P, plan_concepts, plansync


def asks() -> bool:
    """Whether research whose diff changes code asks the person (the Ship these changes? card): only with [run]
    approve on; off, its code is queued as its own task (`landing`)."""
    from agent_runner.state import C
    return C.approve


def landing(tid: str, branch: str, code: list[str], item: str, shown: str) -> bool:
    """`queue` the code and say so in one run-log line; False when it could not (the caller asks instead)."""
    from agent_runner.state import log
    if not (fid := queue(tid, branch, code, item)):
        return False
    log(f'{tid}: research that changes code ({shown}); landing only its findings, the rest queued as {fid} '
        f'(kept on wip/{tid})', tid=tid)
    return True


def block(tid: str, branch: str, ask: str) -> bool:
    """Block `tid` with `ask` in the main checkout's plan and commit it, as `block_parked` does (the caller holds
    the MERGE turn). False when TODO.md has edits or the main checkout is on another branch. (Moved from merge.py
    for its size, F744.)"""
    from agent_runner.state import C, commit_plan, git, plan_rel, ROOT
    hold = ExitStack()
    try:
        if C.plan_external:
            hold.enter_context(plansync.locked(C))
            plansync.pull(C, force=True)
        rel = plan_rel('TODO.md')
        if not C.plan_external and (git('status', '--porcelain', '--', rel).stdout.strip() or branch and
                                    git('branch', '--show-current').stdout.strip() != branch):
            return False
        if tid not in P.open_ids(P.lines(ROOT / rel)):
            return False
        P.block(tid, ask, todo=ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, research whose diff changes code', rel):
            if not C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        return True
    finally:
        hold.close()


def queue(tid: str, branch: str, code: list[str], item: str) -> str:
    """Keep task/<tid>'s whole work on wip/<tid>, file the task that lands its `code` (`plan_concepts.research_rest`),
    and take that code back out of task/<tid> (each file as at the merge base), so its merge lands only the
    findings. The new task's id; '' when it could not (TODO.md busy, a git step refused): task/<tid> is
    unchanged then, and the caller asks the person as before."""
    from agent_runner.state import git
    head = git('rev-parse', '-q', '--verify', f'refs/heads/task/{tid}').stdout.strip()
    base = git('merge-base', branch, head).stdout.strip() if head else ''
    if not base:
        return ''
    with tempfile.TemporaryDirectory() as d:
        env = {'env': {**os.environ, 'GIT_INDEX_FILE': str(Path(d) / 'index')}}
        if git('read-tree', head, **env).returncode:
            return ''
        for f in code:
            had = git('ls-tree', base, '--', f).stdout.split('\t', 1)[0].split()
            step = (('update-index', '--add', '--cacheinfo', f'{had[0]},{had[2]},{f}') if len(had) == 3 else
                    ('update-index', '--force-remove', '--', f))
            if git(*step, **env).returncode:
                return ''
        tree = git('write-tree', **env).stdout.strip()
    title = plan_concepts.title_of(item) if item else tid
    made = git('commit-tree', tree, '-p', head, '-m', f'{tid}: only the findings land; the code waits on wip/{tid}').stdout.strip()
    if not tree or not made or git('branch', '-f', f'wip/{tid}', head).returncode:
        return ''
    if git('update-ref', f'refs/heads/task/{tid}', made, head).returncode:
        return ''
    if not (fid := file_rest(tid, branch, plan_concepts.research_rest(tid, title, code))):
        git('update-ref', f'refs/heads/task/{tid}', head, made)  # its code back: the caller asks the person
    return fid


def file_rest(tid: str, branch: str, text: str) -> str:
    """File `text` as a new task in the main checkout's plan and commit it, as `block` blocks (the
    caller holds the MERGE turn): its id, or '' when TODO.md has edits or the main checkout is on another branch."""
    from agent_runner.state import C, commit_plan, git, log, plan_rel, ROOT
    hold = ExitStack()
    try:
        if C.plan_external:
            hold.enter_context(plansync.locked(C))
            plansync.pull(C, force=True)
        rel = plan_rel('TODO.md')
        if not C.plan_external and (git('status', '--porcelain', '--', rel).stdout.strip() or branch and
                                    git('branch', '--show-current').stdout.strip() != branch):
            return ''
        try:
            fid = P.add(plan_concepts.build_kind(), text, todo=ROOT / rel, pri='normal')
        except (SystemExit, OSError) as e:
            log(f'{tid}: its code could not be queued as a task: {e}', tid=tid)
            return ''
        if not commit_plan(f'Plan: {fid} queues the code research {tid} wrote beyond its findings', rel):
            if not C.plan_external:
                git('checkout', '-q', '--', rel)
            return ''
        return fid
    finally:
        hold.close()
