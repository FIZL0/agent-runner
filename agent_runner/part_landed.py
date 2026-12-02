"""B969: after a task lands as part (merged, its plan line still open), the queue must not strand on it.

A session that cut its scope may have filed the rest with `plan add` and left the plan uncommitted: the runner then
saved that to leftover/<ID> and the follow-up never reached the plan. `after_part` applies the leftover's new plan
items through the plan tools (`plan.add`), and when the task is still open with nothing filed for the rest, blocks it
on a person (it lists under Needs you) instead of starting it again and again.
"""
from __future__ import annotations

import re

from agent_runner import plan as P, plansync
from agent_runner import state as S
from agent_runner.state import commit_plan, EV_LEFT, git, log, note, plan_rel


def leftovers(tid: str) -> list[str]:
    """The leftover/<tid> branches (and -2, -3 …) the runner saved."""
    refs = git('for-each-ref', '--format=%(refname:short)', f'refs/heads/leftover/{tid}',
               f'refs/heads/leftover/{tid}-*').stdout.split()
    return [r for r in refs if re.fullmatch(rf'leftover/{re.escape(tid)}(-\d+)?', r)]


def new_items(ref: str, rel: str) -> list[tuple[str, str]]:
    """(id, text) of the open plan items the leftover commit `ref` adds to `rel` over its parent."""
    diff = git('diff', '--unified=0', f'{ref}^', ref, '--', rel).stdout.splitlines()
    out = []
    for l in diff:
        if not l.startswith('+') or l.startswith('+++'):
            continue
        m = re.match(r'- \[ \] \*\*([^\s*]+)\*\*\s*(.*)$', l[1:])
        if m and m.group(2).strip():
            out.append((m.group(1).rstrip('.'), m.group(2).strip()))
    return out


def _prefix(tid: str, new: str) -> str:
    """The prefix `plan add` takes: the parent's id for a split (F24a), else the id's kind letters."""
    if re.fullmatch(re.escape(tid) + r'[a-z]', new):
        return tid
    return re.match(r'[A-Za-z]+', new).group(0) if re.match(r'[A-Za-z]+', new) else 'F'


def apply_leftover(tid: str, todo, done, rel: str) -> tuple[list[str], int]:
    """File in the plan each item a leftover of `tid` added whose text the plan does not hold (its id may be taken
    by now, so `plan add` gives it a fresh one). Returns (the new ids, how many the plan held already)."""
    texts = {P.one_line(l.split('**', 2)[-1]).strip() for p in (todo, done) for l in P.lines(p) if P.ITEM.match(l)}
    filed, held = [], 0
    for ref in leftovers(tid):
        for new, text in new_items(ref, rel):
            if P.one_line(text).strip() in texts:
                held += 1
                continue
            pri = (m.group(1) if (m := P.PRI_TAG.search(text)) else None)
            got = P.add(_prefix(tid, new), text, where=None if pri else 'bottom', todo=todo, done=done, pri=pri)
            texts.add(P.one_line(text).strip())
            filed.append(got)
    return filed, held


def after_part(tid: str, branch: str) -> str:
    """Run after `tid` merged as part. Returns what it did: 'filed X, Y', 'blocked' or ''."""
    C = S.C
    if not C.plan_external:
        return _after_part(tid, branch)
    with plansync.locked(C):
        plansync.pull(C, force=True)
        return _after_part(tid, branch)


def _after_part(tid: str, branch: str) -> str:
    rel = plan_rel('TODO.md')
    C, ROOT = S.C, S.ROOT
    todo, done = (C.todo, C.done) if C.plan_external else (ROOT / rel, ROOT / plan_rel('DONE.md'))
    if not C.plan_external and (git('branch', '--show-current').stdout.strip() != branch
                                or git('status', '--porcelain', '--', rel).stdout.strip()):
        return ''  # somebody mid-edit, or another branch out: never commit theirs
    if tid not in P.open_ids(P.lines(todo)):
        return ''
    rels = [rel, plan_rel('DONE.md')]
    filed, held = apply_leftover(tid, todo, done, rel)
    if filed:
        if not commit_plan(f'Plan: {", ".join(filed)}, the rest of {tid} its session filed but left uncommitted', *rels):
            if not C.plan_external:
                git('checkout', '-q', '--', rel)
            return ''
        for t in filed:
            note(f'{t}: filed from leftover of {tid}')
        log(f'{tid}: landed as part; the follow-ups its session left uncommitted are filed: {", ".join(filed)}')
        return 'filed ' + ', '.join(filed)
    from agent_runner.outcome import follow_ups
    if held or follow_ups(C, tid):  # the rest is in the plan already
        return ''
    P.block(tid, f'DECIDE: {tid} landed only part of its work and filed nothing for the rest: '
            f'file the rest as a task, change the task, or tick it; `plan unblock {tid}` starts it again',
            todo=todo, after=[])
    if not commit_plan(f'Plan: block {tid}, landed as part with nothing filed for the rest', rel):
        if not C.plan_external:
            git('checkout', '-q', '--', rel)
        return ''
    note(f'{tid}: LEFT FOR A HUMAN — landed as part, nothing filed for the rest')
    log(f'{tid}: LEFT FOR A HUMAN — landed as part with nothing filed for the rest; blocked on a person instead of '
        f'starting it again', EV_LEFT, tid, why='landed as part with nothing filed for the rest')
    return 'blocked'
