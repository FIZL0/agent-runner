"""F655 (concept K40, option C): the Needs you digest. Once a day, from `[run] needs_digest` o'clock, the run says
in one line what waits on the person: how many items, how many are older than a week, and how many carry a
recommended answer. The run page shows it as a card at the top of Needs you (until closed for the day) with one tap
to take every recommended answer, and a home screen app with notifications on gets it as one push. Nothing is ever
answered without that tap."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

WEEK_MIN = 7 * 24 * 60
FILE = 'needs-digest.json'  # under the notes: {'sent': day the push went, 'closed': day the card was closed}


def age_minutes(age: str) -> int:
    """`plan.age`'s short words ('now', '5m', '2h', '3d') in minutes; 0 when they do not parse."""
    m = re.fullmatch(r'(\d+)([mhd])', (age or '').strip())
    return int(m[1]) * {'m': 1, 'h': 60, 'd': 1440}[m[2]] if m else 0


def recommended(row: dict) -> str:
    """A DECIDE row's recommended answer (the value of its answer marked recommended); '' when it has none."""
    if row.get('label') != 'DECIDE' or row.get('picks'):
        return ''
    for a in row.get('answers') or []:
        if (a.get('rec') or '(recommended)' in str(a.get('label', ''))) and a.get('value'):  # F713: rec, no suffix
            return str(a['value'])
    return ''


def _n(k: int, one: str) -> str:
    return f'{k} {one}{"" if k == 1 else "s"}'


def summary(needs: list[dict], review: int = 0) -> dict:
    """What the digest says about the Needs you rows `needs`: {'count', 'old', 'recs': [{'id', 'value', 'ask'}],
    'line'}. F733d: `review`, the changes waiting on the Review tab, are counted in a sentence of their own."""
    recs = [{'id': r['id'], 'value': v, 'ask': str(r.get('ask_short') or r.get('ask') or r.get('title') or '')}
            for r in needs if r.get('id') and (v := recommended(r))]
    old = sum(1 for r in needs if age_minutes(str(r.get('age') or '')) >= WEEK_MIN)
    parts = [f'Needs you: {_n(len(needs), "item")}']
    if old:
        parts.append(f'{old} older than a week')
    line = ', '.join(parts) + '.'
    if recs:
        line += f' {_n(len(recs), "item")} {"has" if len(recs) == 1 else "have"} a recommended answer.'
    if review:
        line += f' {_n(review, "change")} to review.'
    return {'count': len(needs), 'old': old, 'recs': recs, 'line': line, 'review': review}


def hour_of(value) -> int | None:
    """`[run] needs_digest`: the hour (0-23) the digest starts each day; None when off."""
    if value is False or value is None or str(value).strip().lower() in ('off', 'false', ''):
        return None
    try:
        h = int(value)
    except (TypeError, ValueError):
        return None
    return h if 0 <= h <= 23 else None


def load(path: Path) -> dict:
    try:
        d = json.loads(path.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(path: Path, d: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(d))
        tmp.replace(path)
    except OSError:
        pass


def started(hour: int | None, now: dt.datetime) -> bool:
    return hour is not None and now.hour >= hour


def card(needs: list[dict], hour: int | None, now: dt.datetime, state: dict, review: int = 0) -> dict | None:
    """The snapshot's `needs_digest`: today's digest once its hour has come, while something needs the person and
    the card was not closed today; else None."""
    if not (needs or review) or not started(hour, now) or state.get('closed') == now.date().isoformat():
        return None
    return summary(needs, review)


def push_due(needs: list[dict], hour: int | None, now: dt.datetime, state: dict, review: int = 0) -> str:
    """The push line due now ('' when none): once a day, from the digest's hour, when something needs the person.
    `mark_sent` marks the day in `state` once the push went (the caller saves it)."""
    today = now.date().isoformat()
    if not (needs or review) or not started(hour, now) or state.get('sent') == today:
        return ''
    return summary(needs, review)['line']


def mark_sent(state: dict, now: dt.datetime) -> None:
    state['sent'] = now.date().isoformat()


# --- the run's side: its settings and notes ------------------------------------------------------------------------

def _hour() -> int | None:
    from agent_runner import state as S
    return hour_of(S.C.run.get('needs_digest', 9))


def _path() -> Path:
    from agent_runner import state as S
    return S.C.notes(FILE)


def snapshot_card(needs: list[dict], now: dt.datetime | None = None, review: int = 0) -> dict | None:
    try:
        return card(needs, _hour(), now or dt.datetime.now(), load(_path()), review)
    except Exception:  # noqa: BLE001 - no settings or notes: no digest
        return None


def tick(send, snap: dict, now: dt.datetime | None = None) -> bool:
    """The run page's watch loop: send today's digest line with `send(payload)` once it is due; the day counts as
    sent only once a device took it. Whether one went."""
    path, now = _path(), now or dt.datetime.now()
    state = load(path)
    line = push_due(snap.get('needs') or [], _hour(), now, state, (snap.get('needs_review') or {}).get('count', 0))
    if not line or not send({'title': 'Needs you', 'body': line, 'hash': ''}):
        return False
    mark_sent(state, now)
    save(path, state)
    return True


def close(now: dt.datetime | None = None) -> dict:
    """The card's Close: it stays away until tomorrow's digest."""
    path = _path()
    state = load(path)
    state['closed'] = (now or dt.datetime.now()).date().isoformat()
    save(path, state)
    return {'ok': True, 'code': 0, 'out': 'Closed until tomorrow.', 'argv': []}


def take_all(needs: list[dict], answer) -> dict:
    """The card's Take all recommended: each item with a recommended answer gets it, as its own button would
    (`answer(tid, value, button=True)`). Items without one are left for the person."""
    done, failed = [], []
    for r in summary(needs)['recs']:
        res = answer(r['id'], r['value'], button=True)
        (done if res.get('ok') else failed).append(r['id'])
    if not done and not failed:
        return {'ok': True, 'code': 0, 'out': 'No item has a recommended answer.', 'argv': []}
    out = f'Took the recommended answer for {_n(len(done), "item")}.'
    if failed:
        out += f' Could not answer {", ".join(failed)}.'
    return {'ok': not failed, 'code': 0 if not failed else 1, 'out': out, 'said': out, 'argv': [], 'taken': done}
