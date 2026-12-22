"""F427c: the run reads the until checks its blocked tasks wait on, by itself, and reopens a task once all of its checks
pass. Off the scheduling thread, every EVERY s; each distinct check runs once a round however many tasks wait on it,
and none runs with no task waiting. No agent session and no model call: `until.run` only.

A check that cannot run for CANNOT_ASK s, or has not passed for STALE_ASK s, is one Needs you item (`asks`) that
says which check, its last words and how to free the task; it goes by itself once the check passes or nothing
waits on it."""

from __future__ import annotations

import datetime as dt
import json
import os
import threading
import time

from agent_runner import plan as P, until
from agent_runner import state as S

EVERY = 120.0               # s between rounds
CANNOT_ASK = 30 * 60.0      # s a check cannot run, with tasks waiting, before it is a Needs you item
STALE_ASK = 3 * 86400.0     # s a check has not passed, with tasks waiting, before it is a Needs you item
LABEL = 'UNTIL'             # the Needs you label
PREFIX = 'until-'           # a Needs you item's id: until-<check>
_LOCK = threading.Lock()
_BUSY = threading.Lock()    # one round at a time
_NEXT = [0.0]               # when the next round is due (time.time())


def _file():
    return S.C.notes('until-watch.json')


def read(c=None) -> dict[str, dict]:
    """{check: {'waiting': since, 'cannot': since or 0, 'state', 'said', 'tasks': [ids]}} as the last round left it."""
    try:
        d = json.loads((c or S.C).notes('until-watch.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return {}
    return {k: r for k, r in d.items() if isinstance(r, dict)} if isinstance(d, dict) else {}


def _write(d: dict[str, dict]) -> None:
    tmp = _file().with_suffix('.json-tmp')
    try:
        tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
        os.replace(tmp, _file())
    except OSError as e:
        S.log(f'could not note the until checks ({e})')


def waiters(ls: list[str]) -> dict[str, list[str]]:
    """{task: its until checks} of TODO.md's lines `ls`."""
    return {tid: got for _, box, tid, _, i in P.iter_tasks(ls) if box == '~' and (got := P.until_of(ls, i))}


def round_(branch: str, now: float | None = None, run=None, reopen=None) -> list[str]:
    """One round: run each check some task waits on once, note what it said, and reopen the tasks whose checks all
    passed (`reopen(branch, ids)` -> the ids it reopened; `land.reopen_until`). The ids reopened."""
    now = time.time() if now is None else now
    run = run or until.run
    if reopen is None:
        from agent_runner.land import reopen_until as reopen
    waits = waiters(S.plan_text(branch))
    checks = sorted({c for cs in waits.values() for c in cs})
    got = {}
    for c in checks:
        try:
            got[c] = run(c)
        except Exception as e:  # noqa: BLE001 - a check never stops the round
            got[c] = (until.CANNOT, str(e) or type(e).__name__)
    with _LOCK:
        old, d = read(), {}
        for c in checks:
            state, said = got[c]
            o = old.get(c, {})
            asked = o.get('cannot') and now - o['cannot'] >= CANNOT_ASK  # a shown item stays until the check passes
            d[c] = {'at': now, 'waiting': o.get('waiting') or now, 'state': state, 'said': ' '.join(str(said).split())[:240],
                    'cannot': 0 if state == until.PASSED else (o.get('cannot') or now) if state == until.CANNOT
                    else o['cannot'] if asked else 0,
                    'tasks': sorted(t for t, cs in waits.items() if c in cs)}
            if state == until.PASSED:
                d[c]['waiting'] = now  # passed: the 3 days count afresh
        _write(d)
    ready = [t for t, cs in waits.items() if all(got[c][0] == until.PASSED for c in cs)]
    return reopen(branch, ready) if ready else []


def recheck_round(branch: str, run=None, reopen=None) -> list[str]:
    """B1190b: one round of the asks' rechecks (recheck.round_ on the main checkout's plan); the tasks whose checks all
    passed are reopened together by `reopen(branch, [(id, note)])` (`land.reopen_recheck`). The ids reopened."""
    from agent_runner import recheck
    if reopen is None:
        from agent_runner.land import reopen_recheck as reopen
    picks: list[tuple[str, str]] = []
    recheck.round_(todo=S.ROOT / S.plan_rel('TODO.md'), run=run,
                   reopen=lambda t, n: picks.append((t, n)))
    return reopen(branch, picks) if picks else []


def tick(branch: str, now: float | None = None) -> bool:
    """Each tick of the run: start a round on a thread of its own when one is due and none is going. True when started."""
    now = time.time() if now is None else now
    if now < _NEXT[0] or not _BUSY.acquire(blocking=False):
        return False
    _NEXT[0] = now + EVERY

    def go():
        try:
            from agent_runner import tool_rematch  # B1193
            tool_rematch.round_(branch)
        except Exception as e:  # noqa: BLE001 - the watch never ends the run
            S.log(f'tool rematch: {type(e).__name__}: {e}')
        try:
            from agent_runner import auto_decide  # F834
            auto_decide.run_round(branch)
        except Exception as e:  # noqa: BLE001 - the watch never ends the run
            S.log(f'taken decides: {type(e).__name__}: {e}')
        try:
            recheck_round(branch)  # B1190b
        except Exception as e:  # noqa: BLE001 - the watch never ends the run
            S.log(f'rechecks: {type(e).__name__}: {e}')
        try:
            round_(branch)
        except Exception as e:  # noqa: BLE001 - the watch never ends the run
            S.log(f'until checks: {type(e).__name__}: {e}')
        finally:
            _BUSY.release()
    threading.Thread(target=go, name='until-watch', daemon=True).start()
    return True


def ask_text(check: str, r: dict, c=None, cannot: bool = False) -> str:
    name = until.label(check, c)
    ts = ', '.join(r.get('tasks', []))
    how = f'free {ts} with Unblock (plan unblock), or fix it'
    if cannot:
        return f'{name} could not be checked for 30 min: {r.get("said") or "no words"}; {how}'
    return f'{name} has not passed in 3 days: {r.get("said") or "no words"}; {how}'


def asks(c=None, now: float | None = None) -> list[tuple]:
    """The checks that cannot run for CANNOT_ASK, or have not passed for STALE_ASK, as Needs you items in `plan.asks`'s
    shape with the stamp eighth."""
    now = time.time() if now is None else now
    out = []
    try:
        for check, r in sorted(read(c).items()):
            if not r.get('tasks') or r.get('state') == until.PASSED:
                continue
            cannot = r.get('cannot') or 0
            dated = _day_of(check) is not None  # F586: a date wait is never stale; _due_asks says when it is late
            since = cannot if cannot and now - cannot >= CANNOT_ASK else \
                r.get('waiting') if not dated and r.get('waiting') and now - r['waiting'] >= STALE_ASK else 0
            if since:
                out.append((LABEL, PREFIX + check, '', ask_text(check, r, c, since == cannot), '', until.label(check, c), False,
                            dt.datetime.fromtimestamp(since).strftime('%Y-%m-%d %H:%M')))
        out += _due_asks(c, now, until.today())
    except (OSError, ValueError, TypeError, AttributeError, SystemExit):
        return []
    return out


# --- F586: a date wait is a schedule, not a fault: the Scheduled list, and Needs you only once the date has passed ----

DUE_PREFIX = 'until-due-'   # a Needs you item's id for a date that passed with its task still not started


def _day_of(check: str):
    if not check.startswith('date:'):
        return None
    try:
        return dt.date.fromisoformat(check[5:])
    except ValueError:
        return None


def plain_day(d, today) -> str:
    """'Thu Dec 3 · in 3 days' (or today, tomorrow, N days ago)."""
    n = (d - today).days
    when = 'today' if n == 0 else 'tomorrow' if n == 1 else f'in {n} days' if n > 1 else f'{-n} days ago'
    return f'{d.strftime("%a %b")} {d.day} · {when}'


def scheduled(ls: list[str], today=None) -> list[dict]:
    """The tasks of TODO.md's lines `ls` that wait for a date still ahead (or today), soonest first:
    [{id, title, date (YYYY-MM-DD), when ('Wed Dec 3 · in 3 days')}]."""
    from agent_runner.plan_concepts import short_title, title_of
    today = today or until.today()
    out = []
    for _, box, tid, _, i in P.iter_tasks(ls):
        if box != '~':
            continue
        days = [d for c in P.until_of(ls, i) if (d := _day_of(c))]
        if days and (d := max(days)) >= today:
            out.append({'id': tid, 'title': short_title(title_of(ls[i])), 'date': d.isoformat(), 'when': plain_day(d, today)})
    return sorted(out, key=lambda r: (r['date'], r['id']))


def status_line(ls: list[str], today=None) -> str:
    """'scheduled: R20 Measure the context savings, Wed Dec 3; …' or '' with nothing scheduled."""
    rows = scheduled(ls, today)
    return 'scheduled: ' + '; '.join(f'{r["id"]} {r["title"]}, {r["when"].split(" · ")[0]}' for r in rows) if rows else ''


def _due_asks(c, now: float, today) -> list[tuple]:
    """A date check whose day has gone by (a day of grace) and still has tasks waiting: one Needs you item each."""
    from agent_runner.plan_concepts import short_title, title_of
    out = []
    try:
        ls = (c or S.C).todo.read_text(encoding='utf-8').splitlines()
    except (OSError, AttributeError):
        ls = []
    lines = {tid: ls[i] for _, box, tid, _, i in P.iter_tasks(ls) if box == '~'}
    last = {tid: max(ds) for _, box, tid, _, i in P.iter_tasks(ls) if box == '~'
            if (ds := [d for x in P.until_of(ls, i) if (d := _day_of(x))])}  # a task's latest date wait
    for check, r in sorted(read(c).items()):
        d = _day_of(check)
        if d is None or not r.get('tasks') or (today - d).days < 1:
            continue
        late = [t for t in r['tasks'] if t in lines and last.get(t) == d]  # still blocked, no later date ahead
        if not late:
            continue
        names = ', '.join(f'{t} {short_title(title_of(lines[t]))}' for t in late)
        out.append((LABEL, DUE_PREFIX + check[5:], '',
                    f'{names} was due {d.strftime("%b")} {d.day} but has not started', '', f'due {d.isoformat()}', False,
                    dt.datetime.combine(d, dt.time()).strftime('%Y-%m-%d %H:%M')))
    return out
