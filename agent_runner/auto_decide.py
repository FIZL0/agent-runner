"""F834, F838: a DECIDE with a recommended answer takes that answer by itself once it has waited `[run]
decide_default_after` hours (48; 0 = off) under Needs you, with a note that says how to undo it (`plan undo-taken
ID`), and once in `since` ("went with the recommendation on ..."). A question about releases, money, secrets,
deletes, a tool or a login always waits for the person (`STAYS`)."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from agent_runner import plan as P

TAKE_AFTER = 3 * 24 * 3600
EV_DECIDED = 'decided by default'  # F838: the run went with task `id`'s recommended `answer`
FILE = 'taken-decides.json'
# words of an answer that only closes (drop, skip, shelve, no change) or re-queues (retry, later) the work
SAFE = re.compile(r'\b(no|not now|drop|close|skip|shelve|leave|keep|later|re-?queue|retry|try again|as is|'
                  r'no change|nothing|ignore)\b', re.I)
RISKY = re.compile(r'\b(build|ship|release|publish|push|delete|remove|merge|deploy|rewrite|rework|plan it|add|implement|create|make|write|start|fix|change|but|then|instead)\b', re.I)


# F838: what a question or answer touches that always waits for the person, whatever the wait
STAYS = re.compile(r'\b(releases?|released|version|tag|publish\w*|money|pay\w*|price\w*|cost\w*|budget|billing|'
                   r'invoice|subscription|secrets?|tokens?|passwords?|api ?keys?|credentials?|signing|certificates?|'
                   r'delet\w*|remov\w*|wipe\w*|eras\w*|purg\w*|destroy\w*|logins?|log ?in|sign ?in|tool:|devices?|'
                   r'iphone|phone|connect)\b', re.I)


def after_hours() -> float:
    """[run] decide_default_after in hours (0 = off); 72 when no config is loaded."""
    from agent_runner import state as S
    try:
        v = S.C.run.get('decide_default_after', 48)
    except AttributeError:
        return TAKE_AFTER / 3600
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def may_take(tid: str, why: str, rec: str) -> bool:
    """F838: whether the run may go with `rec` for task `tid`'s DECIDE `why`: never a release (V) task, and never
    one whose question or answer is about releases, money, secrets, deletes, a tool or a login."""
    return not tid.startswith('V') and not STAYS.search(f'{why} {rec}')


def only_closes(option: str) -> bool:
    """True when answer `option` only closes or re-queues work."""
    o = re.sub(r'\(recommended\)', '', option, flags=re.I)
    return bool(SAFE.search(o)) and not RISKY.search(o)


def _file(todo) -> Path:
    return Path(todo).resolve().parent.parent / '.runner' / FILE


def _load(todo) -> dict:
    try:
        d = json.loads(_file(todo).read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(todo, d: dict) -> None:
    f = _file(todo)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1), encoding='utf-8')


def _why(ls: list[str], tid: str) -> str:
    """Task `tid`'s whole DECIDE why, its `(asked …)` stamp on."""
    i = P._find(ls, tid)
    tail = ls[i + len(P._item_block(ls, i)) - 1]
    m = re.search(r'BLOCKED: (DECIDE: .*)$', tail)
    return m.group(1) if m else ''


def recommended(tid: str, what: str, why: str) -> str:
    from agent_runner.need_detail import decide_options
    opts, _ = decide_options(tid, what, f'DECIDE: {why}')
    rec = [o for o in opts if o.get('rec')]
    return str(rec[0].get('name') or '') if len(rec) == 1 else ''


def due(todo, now: float | None = None, wait: float | None = None) -> list[tuple[str, str, str]]:
    """(task id, its recommended answer, its whole why) of each DECIDE that may take its answer now."""
    now = dt.datetime.now().timestamp() if now is None else now
    hours = after_hours() if wait is None else wait
    if hours <= 0:
        return []
    ls, undone = P.lines(todo), _load(todo).get('undone', [])
    out = []
    for a in P.asks(todo):
        if a[0] != 'DECIDE' or a[1] in undone:
            continue
        why = _why(ls, a[1])
        m = P.ASKED.search(why)
        if not m or now - dt.datetime.strptime(m.group(1), '%Y-%m-%d %H:%M').timestamp() < hours * 3600:
            continue
        rec = recommended(a[1], a[3], why[len('DECIDE: '):])
        if rec and may_take(a[1], why, rec):
            out.append((a[1], rec, why))
    return out


def waited(hours: float | None = None) -> str:
    """'48 h', or '3 days' for whole days past two."""
    h = after_hours() if hours is None else hours
    return f'{h / 24:g} days' if h > 48 and h % 24 == 0 else f'{h:g} h'


def note_for(tid: str, rec: str) -> str:
    return (f'your answer (DECIDE, taken by the runner after {waited()} unanswered): {rec} — undo with '
            f'`{P.PROG} plan undo-taken {tid}`, which asks it again')


def round_(todo, reopen=None, now: float | None = None) -> list[str]:
    """Take the recommended answer of each due DECIDE (`reopen(tid, note)`, P.unblock by default), keeping its why
    so `undo` can ask it again. The ids taken."""
    reopen = reopen or (lambda t, n: P.unblock(t, n, todo=todo))
    d, done = _load(todo), []
    for tid, rec, why in due(todo, now):
        try:
            reopen(tid, note_for(tid, rec))
        except Exception:  # noqa: BLE001 - tried again next round
            continue
        d.setdefault('taken', {})[tid] = {'why': why, 'answer': rec}
        done.append(tid)
    if done:
        _save(todo, d)
    return done


def undo(tid: str, todo=None) -> str:
    """Ask task `tid`'s DECIDE again, as it was before the runner took its answer; it is never taken again."""
    todo, _ = P.ensure(todo)
    d = _load(todo)
    got = d.get('taken', {}).pop(tid, None)
    if not got:
        raise SystemExit(f'{P.PROG}: the runner took no answer for {tid}')
    P.block(tid, got['why'], todo=todo, after=[])
    d.setdefault('undone', []).append(tid)
    _save(todo, d)
    return f'{tid} asks again: {got["why"]}'


def run_round(branch: str) -> list[str]:
    """One round on the main checkout's plan, committed there as a plan commit (holding MERGE; left alone with
    uncommitted TODO.md edits or off `branch`). The ids taken."""
    from agent_runner import plansync
    from agent_runner import state as S
    if not S.MERGE.acquire(blocking=False):
        return []
    try:
        if not S.C.plan_external:
            return _run_round(branch)
        with plansync.locked(S.C):
            plansync.pull(S.C, force=True)
            return _run_round(branch)
    finally:
        S.MERGE.release()


def _run_round(branch: str) -> list[str]:
    from agent_runner import state as S
    rel = S.plan_rel('TODO.md')
    if S.git('branch', '--show-current').stdout.strip() != branch or S.git('status', '--porcelain', '--', rel).stdout.strip():
        return []
    todo = S.ROOT / rel
    before = _load(todo)
    ids = round_(todo)
    if not ids:
        return []
    if not S.commit_plan(f'Plan: take the recommended answer of {", ".join(ids)} ({waited()} unanswered)', rel):
        S.git('checkout', '-q', '--', rel)
        _save(todo, before)
        return []
    for t in ids:
        got = _load(todo).get('taken', {}).get(t, {})
        S.note(f'{t}: went with the recommendation after {waited()}; undo: plan undo-taken {t}')
        S.log(f'{t}: went with the recommendation after {waited()}', EV_DECIDED, t, answer=got.get('answer', ''))
    return ids
