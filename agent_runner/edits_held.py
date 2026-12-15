"""B1034: a tested merge held by uncommitted edits in the main checkout for over ASK_AFTER s raises one Needs you
item: an ask file for the task (`asks.ask_file`) saying what to do, written once per hold, beside the STOPPED
alarm `loop` repeats every REMIND_EVERY. `forget` (the edits are gone, the merge goes on) clears it."""

from __future__ import annotations

import json
import os
import time

from agent_runner import state as S

ASK_AFTER = 30 * 60  # s a merge may wait on a person's edits before it asks them under Needs you
_ASKED: set[str] = set()  # tasks asked about during this hold


def held(tid: str, why: str, since: float, now: float | None = None, c=None) -> bool:
    """Called while `tid`'s merge waits on the main checkout's edits since `since`: past ASK_AFTER, write its ask
    file once. True when it was written by this call."""
    from agent_runner import asks
    if tid in _ASKED or (now if now is not None else time.time()) - since <= ASK_AFTER:
        return False
    _ASKED.add(tid)
    f = asks.ask_file(tid, c)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f'{tid}.json-tmp')
    tmp.write_text(json.dumps({
        'summary': f'Commit or move aside your unsaved edits in the main checkout: {tid} is tested and cannot merge',
        'where': 'the main checkout of the project',
        'steps': ['Commit your edits there, or move them to a branch of their own'],
        'expect': [f'{tid} merges within a minute'],
        'held_by_edits': why, 'edited': sorted(S.edited())}, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, f)
    S.alarm(f'{tid} needs you: still not merging after 30 min', f'{why}. Commit those edits, or move them aside.')
    return True


def forget(tid: str, c=None) -> None:
    """The hold is over: take its ask file away (only one this module wrote)."""
    from agent_runner import asks
    _ASKED.discard(tid)
    f = asks.ask_file(tid, c)
    try:
        if 'held_by_edits' in json.loads(f.read_text(encoding='utf-8')):
            f.unlink()
    except (OSError, ValueError, TypeError):
        pass


def _detail(tid: str, summary: str, title: str, c=None) -> dict:
    """T50: the card's and popup's words as `need_detail.detail` gives every item (the page reads its steps, so a
    bare string there broke the whole Needs you list); a plain one when it cannot be read."""
    try:
        from agent_runner import need_detail
        return need_detail.detail('BLOCKED', tid, summary, title, '')
    except Exception:  # noqa: BLE001 - the card still shows, with its summary as its one step
        return {'said': 'Needs you', 'title': title, 'where': '', 'summary': summary, 'lead': [], 'steps': [summary],
                'expect': [], 'notes': [], 'shots': []}


def cards(c=None) -> list[dict]:
    """F697: a Needs you row per held merge's ask file (no plan line is blocked for it)."""
    from agent_runner import asks
    d = asks.ask_file('x', c).parent
    out = []
    by_edits: dict[str, dict] = {}  # B1162: one item for every merge held by the same edits
    for f in sorted(d.glob('*.json')) if d.is_dir() else []:
        try:
            a = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(a, dict) or 'held_by_edits' not in a:
            continue
        key = '\n'.join(a.get('edited') or []) or f.stem
        if key in by_edits:
            row = by_edits[key]
            row['held'].append(f.stem)
            row['title'] = f'{", ".join(row["held"])} held by edits'
            row['what'] = row['ask'] = row['ask_short'] = (
                f'Commit or move aside your unsaved edits in the main checkout: {len(row["held"])} tested tasks '
                f'cannot merge ({", ".join(row["held"])})')
            row['detail']['title'] = row['title']
            continue
        s = a.get('summary', '')
        title = f'{f.stem} held by edits'
        out.append({'label': 'BLOCKED', 'id': f.stem, 'concept': '', 'title': title, 'what': s,
                    'url': '', 'ask': s, 'ask_short': s, 'age': '', 'detail': _detail(f.stem, s, title, c),
                    'edits_held': True, 'options': [], 'answers': [], 'held': [f.stem]})
        by_edits[key] = out[-1]
    return out


_STALL: set[str] = set()  # F800: the edited files a stall notify was sent for, during this run


def plan_only(files, c=None) -> bool:
    """F800: every one of `files` (paths from the checkout's root) is the plan's own file (plan/TODO.md, …):
    runner or control bookkeeping the runner may commit itself."""
    c = c or S.C
    try:
        rel = c.plan_dir.resolve().relative_to(c.root.resolve()).as_posix()
    except (ValueError, OSError, AttributeError):
        rel = 'plan'
    files = list(files)
    return bool(files) and all(f == rel or f.startswith(rel.rstrip('/') + '/') for f in files)


def notify_once(files, title: str, body: str) -> bool:
    """F800: one notify per stall (the same edited files), not one per task every few minutes. True when sent."""
    key = '\n'.join(sorted(files)) or '?'
    if key in _STALL:
        return False
    _STALL.add(key)
    S.alarm(title, body)
    return True


def stall_over() -> None:
    """The main checkout is clear again: the next stall notifies anew."""
    _STALL.clear()


# --- B1162: plan lines the runner itself wrote never hold a merge -------------------------------------------------

import re as _re

_MARK = _re.compile(r'^\s*- \[[ xX]\] \*\*[A-Z]+\d+[a-z]*\*\*')  # a task line: added, ticked or blocked


def runner_lines_only(diff: str) -> bool:
    """B1162: every changed line of this unified diff (of the plan's files) is a task line (the runner's add, tick or
    BLOCKED mark) or blank; a person's prose, headings or notes make it False."""
    seen = False
    for ln in diff.splitlines():
        if ln.startswith(('+++', '---')) or not ln[:1] in ('+', '-'):
            continue
        body = ln[1:]
        if body.strip() and not _MARK.match(body):
            return False
        seen = True
    return seen


def commit_runner_lines(git, c=None) -> bool:
    """B1162: the main checkout's only edits are the plan's own files and only task lines in them: commit them as
    the runner (no merge waits on them, no Needs you item). True when committed."""
    files = sorted(set(git('diff', '--name-only', 'HEAD').stdout.split()))
    if not files or not plan_only(files, c) or git('ls-files', '--others', '--exclude-standard').stdout.strip():
        return False
    if not runner_lines_only(git('diff', 'HEAD', '--', *files).stdout):
        return False
    return not git('commit', '-qm', 'plan: commit the runner\'s own plan marks left in the main checkout',
                   '--', *files).returncode
