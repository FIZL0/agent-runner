"""B1190: a BLOCKED or CONFIRM ask can carry a recheck: until checks (until.read; never a command of its own) the
runner repeats by itself. The card stays under Needs you meanwhile; once every check passes the task reopens for its
agent with a note of what passed (a CONFIRM is not ticked). Not yet, or cannot run, leaves the one card as it is and
never makes an until card. Kept as the `recheck` key of the ask file, so answering by hand (which drops the file)
drops the recheck too.
"""
from __future__ import annotations

import json
import re

from agent_runner import plan as P, until
from agent_runner import state as S

KEY = 'recheck'
TAKES = ('BLOCKED', 'CONFIRM')


def refusal(why: str, checks: list[str], c=None) -> str:
    """Why `done --blocked why --recheck checks` is refused, or ''."""
    m = re.match(r'\s*(CONFIRM|DECIDE|BLOCKED):', why or '')
    if not m or m.group(1) not in TAKES:
        return ('--recheck: a DECIDE is a choice no check can see made; ask it without --recheck' if m else
                '--recheck goes with a BLOCKED: or CONFIRM: ask (for a wait on a check alone, use --until)')
    for x in checks:
        try:
            until.read(x, c)
        except until.Refused as e:
            return f'--recheck: {e}'
    return ''


def _file(tid: str, c=None):
    from agent_runner.asks import ask_file
    return ask_file(tid, c or S.C)  # the run's project, never the folder this runs in


def _load(tid: str, c=None) -> dict:
    try:
        d = json.loads(_file(tid, c).read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def keep(tid: str, checks: list[str], c=None) -> None:
    """Store `checks` as task `tid`'s recheck in its ask file, keeping what else the file says."""
    d = _load(tid, c)
    d[KEY] = list(dict.fromkeys(x.strip() for x in checks if x.strip()))
    p = _file(tid, c)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1), encoding='utf-8')


def of(tid: str, c=None) -> list[str]:
    """Task `tid`'s recheck, [] with none."""
    got = _load(tid, c).get(KEY)
    return [str(x) for x in got] if isinstance(got, list) else []


def round_(todo=None, run=None, reopen=None, c=None) -> list[str]:
    """Run each still-asked BLOCKED or CONFIRM task's recheck once (each check once a round); reopen a task whose
    checks all passed (`reopen(tid, note)`, P.unblock by default). The ids reopened."""
    run = run or (lambda x: until.run(x, c))
    reopen = reopen or (lambda t, n: P.unblock(t, n, todo=todo))
    waits = {}
    for a in P.asks(todo):
        if a[0] in TAKES and (cs := of(a[1], c)):
            waits[a[1]] = cs
    got: dict[str, tuple[str, str]] = {}
    for cs in waits.values():
        for x in cs:
            if x not in got:
                try:
                    got[x] = run(x)
                except Exception as e:  # noqa: BLE001 - a check that breaks cannot run; the card stays
                    got[x] = (until.CANNOT, str(e) or type(e).__name__)
    done = []
    for tid, cs in waits.items():
        if all(got[x][0] == until.PASSED for x in cs):
            said = ', '.join(f'{until.label(x, c)} ({got[x][1]})' if got[x][1] else until.label(x, c) for x in cs)
            try:
                reopen(tid, f'reopened: recheck passed: {said}')
            except Exception as e:  # noqa: BLE001 - tried again next round
                S.log(f'{tid}: recheck passed but could not reopen ({e})')
                continue
            done.append(tid)
    return done
