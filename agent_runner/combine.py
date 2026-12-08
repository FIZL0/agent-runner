"""F531: combined tasks. Ready tasks that name the same code file run as one session, not one after another.

Tasks on one file otherwise queue behind each other, each paying its own start-up and merge gate. When the run
picks a task (the lead) and `[run] combine_tasks` is on, `partners` finds the other ready tasks that name one of
its code files (a plain path, not a glob, not in `[run] shared_files`), are in the same kind group, are neither
critical nor `(alone)` nor a release or concept, and that nothing else holds back. They join in plan order while
the sizes added up stay within `[run] task_size`. The session gets `brief_text`: each partner in turn, each
finished with its own `done` (its own commit and tick) on the lead's branch, the lead last; so they share one
start-up and one merge. A partner left unfinished stays open, and a later pick starts it by itself.
"""
from __future__ import annotations

from agent_runner import plan_concepts
from agent_runner import plan_split
from agent_runner import plan as P
from agent_runner.done_docs import docs_only

KINDS = {'B': 'build', 'F': 'build', 'C': 'build', 'T': 'build', 'D': 'docs', 'R': 'research'}


def kind_group(tid: str) -> str:
    """The kind group of task `tid`: B, F, C and T build code; D docs; R research; '' never combines (K, V)."""
    return KINDS.get(tid[:1].upper(), '') if tid else ''


def code_files(files, shared=frozenset(), docs=()) -> set[str]:
    """The plain code file paths in `files`: no glob, no shared file, no docs-only file."""
    return {f for f in files if not any(ch in f for ch in '*?[') and f not in shared
            and not (docs and docs_only([f], list(docs)))}


def group(lead: tuple, todo: list, sizes: dict, most: int, free=lambda t: True, critical=frozenset(),
          alone=frozenset(), shared=frozenset(), docs=()) -> list[tuple]:
    """The tasks of `todo` (sched.tasks tuples, plan order) that join `lead`'s session; [] for none.
    `sizes` {tid: its size}; `most` the [run] task_size (0: no combining); `free(t)`: nothing else holds t back."""
    tid = lead[0]
    kind = kind_group(tid)
    if most <= 0 or not kind or tid in critical or tid in alone or P.release(tid) or plan_concepts.concept(tid):
        return []
    mine = code_files(lead[2], shared, docs)
    total = sizes.get(tid, 0)
    if not mine or total > most:
        return []
    out = []
    for t in todo:
        o = t[0]
        if o == tid or kind_group(o) != kind or o in critical or o in alone or P.release(o) or plan_concepts.concept(o):
            continue
        if not mine & code_files(t[2], shared, docs) or tid in t[3] or o in lead[3]:
            continue
        if total + sizes.get(o, 0) > most or not free(t):
            continue
        total += sizes.get(o, 0)
        out.append(t)
    return out


def size_of(tid: str, ls: list[str], docs=()) -> int:
    """Task `tid`'s size as `[run] task_size` counts it (0 when the plan has no line for it)."""
    i = next((i for i, l in enumerate(ls) if (m := P.ITEM.match(l)) and m.group(3).rstrip('.') == tid), None)
    return 0 if i is None else plan_split.size(P._item_block(ls, i), list(docs))[0]


def on(c) -> bool:
    """`[run] combine_tasks` (default on)."""
    v = c.run.get('combine_tasks', True)
    return v not in (False, 0, 'false', 'off', 'no')


def partners(lead: tuple, running: dict, tried: set, branch: str) -> list[tuple]:
    """`group` for the run: the ready tasks that join `lead`'s session now, claimed first when the plan is shared."""
    from agent_runner import plansync, sched
    from agent_runner.state import C, plan_text
    if not on(C):
        return []
    try:
        most = int(C.run.get('task_size') or 0)
    except (TypeError, ValueError):
        return []
    h = sched.held(running, branch)
    ls = plan_text(branch)
    docs = C.run.get('docs_files') or []
    sizes = {t[0]: size_of(t[0], ls, docs) for t in [lead, *h.todo]}
    out = group(lead, h.todo, sizes, most, lambda t: not sched.holds(t, tried, h) and t[0] not in h.needs,
                h.critical, h.alone, h.shared, docs)
    if plansync.enabled(C):
        out = [t for t in out if plansync.claim(C, t[0], t[2])]
    return out


def brief_text(lead: str, mates: list[tuple], briefs: dict, runner: str) -> str:
    """What the combined session is told after the lead's own brief: each partner's brief, and how to finish each."""
    if not mates:
        return ''
    ids = ', '.join(t[0] for t in mates)
    out = [f'\n\n## Combined tasks: {ids} (with {lead})\n',
           f'This session also carries {ids}: ready tasks that edit the same files as {lead}, combined so they share '
           f'one start-up and one merge. Work on them here, on this branch (task/{lead}), in this order: '
           f'{", ".join([*(t[0] for t in mates), lead])}. Finish each one before the next, with its own '
           f'`{runner} done <ID> "<ID> ..."` (its own commit and tick; its own spec review and CHANGELOG line as for '
           f'{lead}). Run `done` for {lead} last: it ends the session. A combined task you cannot finish: '
           f'`{runner} done <ID> "<msg>" --blocked "<why>"` for it, and go on with the next. '
           f'Do not run `{runner} finish` before {lead} is done.']
    for t in mates:
        out.append(f'\n### {t[0]}\n\n{briefs.get(t[0], "").strip()}')
    return '\n'.join(out) + '\n'
