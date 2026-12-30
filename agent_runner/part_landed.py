"""B969: after a task lands as part (merged, its plan line still open), the queue must not strand on it.

A session that cut its scope may have filed the rest with `plan add` and left the plan uncommitted: the runner then
saved that to leftover/<ID> and the follow-up never reached the plan. `after_part` applies the leftover's new plan
items through the plan tools (`plan.add`), and when the task is still open with nothing filed for the rest, files the
rest as a task and ticks it (B1046), and asks a person only when no text for the rest can be made.
"""
from __future__ import annotations

import re
from pathlib import Path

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


PART_OPTIONS = ('File the rest as a task (recommended)', 'Start it again', 'Tick it done')


def _title(tid: str, todo) -> str:
    """The task's text, its `| files:` tail and tags off, cut to a short title."""
    for l in P.lines(todo):
        m = P.ITEM.match(l)
        if m and m.group(3) == tid:
            text = P.one_line(l.split('**', 2)[-1]).split(' | ')[0]
            text = re.sub(r'^\s*\([^()]*\)\s*', '', text).strip().strip('.')
            return text if len(text) <= 70 else text[:69].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
    return ''


def part_question(tid: str, todo) -> str:
    """B980: the DECIDE line for a task landed as part, in plain words, with its three fixes as buttons."""
    title = _title(tid, todo)
    what = f' "{title}"' if title else ''
    subs = git('log', '-3', '--format=%s', f'--grep=^{tid}\\b', '-E').stdout.strip().splitlines()
    subs = [re.sub(rf'^{re.escape(tid)}\W*', '', s).strip()[:60] for s in reversed(subs)]
    got = '; '.join(s for s in subs if s)
    landed = f' (what landed: {got[:160]})' if got else ''
    return (f'DECIDE: {tid} landed only part of its work{what}{landed}, and nothing is filed for what it left undone. '
            f'What now? [{" / ".join(PART_OPTIONS)}]')


def open_questions(text: str) -> bool:
    """True when a spec still has open questions: an 'Open questions' heading with any item or text under it."""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if re.match(r'\s*#+\s*(open\s+questions?|questions)\b', l, re.I):
            for m in lines[i + 1:]:
                if m.lstrip().startswith('#'):
                    break
                s = m.strip().strip('-*').strip()
                if s and s.lower().rstrip('.') not in ('none', 'n/a', 'no open questions'):
                    return True
    return False


def spec_step_done(tid: str) -> bool:
    """B984: the task's landed commits changed only SPEC.md files, and each holds no open questions."""
    files = {f for f in git('log', '--format=', '--name-only', f'--grep=^{tid}\\b', '-E', 'HEAD').stdout.split() if f}
    if not files or any(Path(f).name != 'SPEC.md' for f in files):
        return False
    for f in files:
        r = git('show', f'HEAD:{f}')
        if r.returncode != 0 or not r.stdout.strip() or open_questions(r.stdout):
            return False
    return True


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
    if spec_step_done(tid):  # B984: the spec step is done; the next session builds it
        note(f'{tid}: landed a complete SPEC.md; its build starts next')
        log(f'{tid}: landed a complete SPEC.md with no open questions; the build session starts next')
        return 'spec'
    if (filed_rest := _file_rest(tid, todo, done, rels)) is not None:
        return filed_rest
    P.block(tid, part_question(tid, todo), todo=todo, after=[])
    if not commit_plan(f'Plan: block {tid}, landed as part with nothing filed for the rest', rel):
        if not C.plan_external:
            git('checkout', '-q', '--', rel)
        return ''
    note(f'{tid}: LEFT FOR A HUMAN — landed as part, nothing filed for the rest')
    log(f'{tid}: LEFT FOR A HUMAN — landed as part with nothing filed for the rest; blocked on a person instead of '
        f'starting it again', EV_LEFT, tid, why='landed as part with nothing filed for the rest')
    return 'blocked'


def _last_summary(tid: str) -> str:
    """The session's last `run finish` summary for `tid`, on one line; '' when it has none."""
    from agent_runner import done_writeup as W
    try:
        said = W.writeup_file(S.C, tid).read_text(encoding='utf-8').strip()
    except OSError:
        said = ''
    said = P.one_line(said or W.logged_writeup(S.C, tid)).replace('|', '/').strip()
    return said if len(said) <= 300 else said[:299].rsplit(' ', 1)[0] + '…'


def _first_sentence(tid: str, todo) -> str:
    """B1298c: the task's whole first sentence, its `| files:` tail and tags off, never cut mid-way."""
    for l in P.lines(todo):
        m = P.ITEM.match(l)
        if m and m.group(3) == tid:
            text = P.one_line(l.split('**', 2)[-1]).split(' | ')[0]
            text = re.sub(r'^\s*\([^()]*\)\s*', '', text).strip()
            return re.split(r'(?<=[.!?])\s+(?=[A-Z`\'"(])', text, maxsplit=1)[0].strip().rstrip('.')
    return ''


def rest_text(tid: str, todo) -> str:
    """B1046: the text of a task for what `tid` left undone: its title, 'the rest of <tid>', the session's last
    summary and the task's files; '' when the task has no text to make one from."""
    title = _first_sentence(tid, todo)
    if not title:
        return ''
    files = ''
    for l in P.lines(todo):
        if (m := P.ITEM.match(l)) and m.group(3) == tid and (f := re.search(r'\|\s*files:\s*([^|]+)', l)):
            files = f' | files: {f.group(1).strip()}'
    said = _last_summary(tid)
    said = f' (left to do, from its last session: {said})' if said else ''
    return f'{title}: the rest of {tid}{said}{files}'


def _file_rest(tid: str, todo, done, rels) -> str | None:
    """B1046: file the rest of `tid` as a task and tick `tid`. None when no text for the rest can be made (ask)."""
    text = rest_text(tid, todo)
    if not text:
        return None
    new = P.add(tid, text, todo=todo, done=done)
    P.tick(tid, todo=todo, done=done)
    if not commit_plan(f'Plan: {new}, the rest of {tid}, which landed as part; tick {tid}', *rels):
        if not S.C.plan_external:
            git('checkout', '-q', '--', *rels)
        return ''
    note(f'{new}: filed as the rest of {tid}, which landed as part; {tid} ticked')
    log(f'{tid}: landed as part with nothing filed for the rest; filed {new} for the rest and ticked {tid}')
    return f'filed {new}'
