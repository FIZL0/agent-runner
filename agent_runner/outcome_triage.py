"""F735: the runner settles a landed task's outcome itself; only what truly needs a person reaches Needs you.

- a skipped check the runner can run (--by runner, or a 'by hand' check that names a headless browser, a screenshot,
  a test...) is queued as a check (T) task after the task;
- what a partial or not-possible task left (--next) is queued as the next try, unless a follow-up is already filed,
  which is just linked (its history keeps it);
- a bug never reproduced becomes one plain line on the 'Try these by hand' list (try it: is the bug gone?);
- what is then left for a person: a leftover (state left behind), or a not-possible with nothing to try next.
`settle` runs once per outcome when its task has landed (`outcome.asks`), so an existing backlog is cleared by the
same rule on upgrade, in every project the runner lists.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import time

MACHINE = re.compile(r'headless|screenshot|chromium|chrome|run shot|\bshot\b|browser|\btests?\b|test suite|\bgate\b|'
                     r'ttyd|curl|pytest|playwright|\blint|log file|\blogs?\b|\bgrep\b|harness|\bCI\b', re.I)
PERSON = re.compile(r'phone|iphone|ipad|android|device|hardware|by eye|by hand|real (?:device|phone|hardware)|smart ?watch|\btv\b|\bcar\b|printer|'
                    r'speaker|login|log in|sign in|person|ears?\b|listen|feel', re.I)

_plan_add = None  # tests swap in a fake: argv -> the id added ('' refused)


def machine_checkable(check: str) -> bool:
    """A check the runner can run on this machine: it names a machine tool and no device or person."""
    return bool(MACHINE.search(check or '')) and not PERSON.search(check or '')


JARGON = ((r'\bttyd\b', 'terminal'), (r'\bheadless\s+', ''), (r'\bchromium\b', 'the browser'),
          (r'\bTUI\b', 'terminal view'))


def plain(text: str) -> str:
    """A by-hand step in plain words: no task ids in brackets, commit hashes or backticks."""
    t = re.sub(r'\s*\((?:[A-Z]+\d+\w*(?:,\s*)?)+\)', '', str(text or ''))
    t = re.sub(r'\b[0-9a-f]{7,40}\b', '', t)
    t = t.replace('`', '')
    for word, said in JARGON:
        t = re.sub(word, said, t, flags=re.I)
    return ' '.join(t.split()).strip(' ;,')


def _add(c, argv: list[str]) -> str:
    """`plan add argv`: the id added, or an open task it looks the same as; '' when it could not be queued. Only
    into the plan of the runner's own project (`c` is state.C): another project's is queued by its own runner."""
    if _plan_add is not None:
        return _plan_add(argv) or ''
    from agent_runner import state as S
    if c is not S.C:
        return ''
    from agent_runner import plan
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            plan.main(['add', *argv])
    except (SystemExit, Exception):  # noqa: BLE001 - a refusal or a broken plan leaves the item as it was
        pass
    if m := re.search(r'\badded ([A-Z]+\d+\w*)', out.getvalue()):
        return m.group(1)
    m = re.search(r'same work:\s*\n\s*([A-Z]+\d+\w*):', err.getvalue())  # already open: link that one
    return m.group(1) if m else ''


def left_behind_only(o: dict) -> bool:
    """F791: the outcome's only item is something left behind; nothing failed, nothing to check or try next."""
    return bool(o.get('leftover')) and str(o.get('result') or 'fixed').lower() == 'fixed' and not (
        o.get('checks') or o.get('by_hand') or o.get('next'))


def _log(msg: str) -> None:
    try:
        from agent_runner import state as S
        S.log(msg)
    except Exception:  # noqa: BLE001 - a log line never stops settling
        pass


def _files(o: dict) -> list[str]:
    return ['--files', ','.join(o['files'])] if o.get('files') else []


def settle(c, tid: str, o: dict, title: str = '') -> dict:
    """`o` with what the runner handles itself taken out of it (queued checks and next tries go into 'filed'), and
    'settled' set; the by-hand steps that truly need a person go on the 'Try these by hand' list."""
    from agent_runner import outcome
    o = dict(o)
    title = plain(title or o.get('asked') or tid)
    filed = list(o.get('filed') or [])
    runner = list(o.get('checks') or [])  # by-hand checks are on the list already (`on_done`): `settle_hand`
    left = []
    for ch in runner:
        got = _add(c, ['T', f'Run the check {tid} ({title}) skipped: {ch}. Check: {ch}', '--after', tid, *_files(o),
                    '--pri', 'low'])
        (filed.append(got) if got else left.append(ch))
    o['checks'] = left
    if o.get('result') == 'check skipped' and not left:
        o['result'] = 'fixed'  # every skipped check is queued: it worked, nothing to decide
    hand = []
    if o.get('result') == outcome.NOT_REPRODUCED:
        hand.append('Try it again and see that the bug is gone: it was never seen on the build')
        o['result'] = 'fixed'
    if o.get('result') in ('partial', 'not possible') and not outcome.follow_ups(c, tid, filed):
        idea = o.get('next') or o.get('idea') or ''
        if idea:
            kind = (re.match(r'[A-Z]+', tid) or [''])[0]
            got = _add(c, [kind if kind in ('B', 'F', 'C', 'T', 'D') else 'F', outcome.next_try(title, tid) + idea,
                        '--after', tid, *_files(o)])
            if got:
                filed.append(got)
    if o.get('result') in ('partial', 'not possible') and (filed or outcome.follow_ups(c, tid, filed)):
        o['result'] = 'fixed'  # what is left is queued or filed: nothing to decide
    o['filed'] = list(dict.fromkeys(filed))
    if left_behind_only(o):  # F791: a cache, an install, a caffeinate that ends: a log line, not a card
        o['left_behind'] = o.pop('leftover')
        o['handled'] = True
        _log(f'{tid} ({title}) left behind: {o["left_behind"]} (handled for you, no card)')
    if hand:
        try:
            got = (outcome._read(c, outcome.HAND).get('items') or {}).get(tid, {}).get('checks') or []
            outcome.keep_by_hand(c, tid, list(dict.fromkeys(got + hand)), title)
        except (OSError, AttributeError):
            pass
    o['by_hand'] = []
    o['settled'] = True
    return o


def settle_hand(c, done: set) -> None:
    """The 'Try these by hand' list: each landed task's checks the runner can run are queued as check tasks and leave
    it; the rest stay, in plain words."""
    from agent_runner import outcome
    r = outcome._read(c, outcome.HAND)
    items = r.get('items') or {}
    changed = False
    for t, v in list(items.items()):
        if t not in done or v.get('settled'):
            continue
        keep = []
        for ch in v.get('checks') or []:
            if machine_checkable(ch) and _add(c, ['T', f'Run the check {t} ({plain(v.get("title") or t)}) skipped: {ch}. '
                                               f'Check: {ch}', '--after', t, '--pri', 'low']):
                continue
            keep.append(plain(ch))
        v.update(checks=keep, settled=True)
        if not keep:
            del items[t]
        changed = True
    if changed:
        outcome._file(c, outcome.HAND).write_text(json.dumps({**r, 'items': items}), encoding='utf-8')


def settle_backlog(c, files, done: set) -> None:
    """Each landed task's outcome file not settled yet: settled now; closed when nothing is left for a person."""
    from agent_runner import outcome
    from agent_runner import state as S
    if _plan_add is None and c is not S.C:
        return  # another project's: its own runner settles it, where its plan can take the queued tasks
    settle_hand(c, done)
    for f in files:
        tid = f.stem
        if tid == outcome.HAND or tid not in done:
            continue
        r = outcome._read(c, tid)
        if not r or r.get('settled'):
            continue
        r = settle(c, tid, r, r.get('asked') or tid)
        if outcome.needs_person(r):
            f.write_text(json.dumps(r), encoding='utf-8')
            continue
        try:
            c.notes('outcome-history', f'{tid}.json').write_text(
                json.dumps({**r, 'why': 'the runner handled it: ' + (', '.join(r['filed']) or 'nothing left'),
                            'at': time.time()}), encoding='utf-8')
        except (OSError, AttributeError):
            pass
        outcome.close(outcome.item_id(tid), c)


# --- F793: Needs you items that wait on the same cause are one card ----------------------------------------------

FOLD_LABELS = ('BLOCKED', 'CONFIRM', 'DECIDE')
_STOP = frozenset('the and for with that this from into your their them then than have has was were will would '
                  'can not cannot does done what when where which while again before after only just also some '
                  'there here need needs ask asks task tasks run runner please'.split())
folded: dict[str, list[str]] = {}  # the first item's id -> the ids folded into it (the last snapshot's)


def _cause_words(row: dict) -> list[str]:
    """The content words of what the person is asked to do: the line up to its reason (';', ' - ', a dash)."""
    t = re.sub(r'^\s*[A-Z]+:\s*', '', str(row.get('what') or row.get('ask') or ''))
    t = re.split(r';|\s[-\u2013\u2014]\s|https?://', t, maxsplit=1)[0]
    return [w for w in re.findall(r'[a-z0-9]+', t.lower()) if len(w) > 2 and w not in _STOP]


def same_cause(a: dict, b: dict) -> bool:
    """Whether two Needs you items wait on the same blocker: one names the other's id, or what they ask shares a run
    of three words (`GitHub Actions billing`) or most of its words."""
    if a.get('label') not in FOLD_LABELS or b.get('label') != a.get('label'):
        return False
    if a.get('options') or b.get('options'):
        return False  # a choice with buttons is its own question
    for x, y in ((a, b), (b, a)):
        if re.search(rf'\b{re.escape(str(y.get("id", "")))}\b', str(x.get('what') or '')) and y.get('id'):
            return True
    wa, wb = _cause_words(a), _cause_words(b)
    if len(wa) < 3 or len(wb) < 3:
        return False
    tri = lambda ws: {tuple(ws[i:i + 3]) for i in range(len(ws) - 2)}  # noqa: E731
    if tri(wa) & tri(wb):
        return True
    sa, sb = set(wa), set(wb)
    return len(sa & sb) / len(sa | sb) >= 0.6


def fold_same_cause(needs: list[dict]) -> list[dict]:
    """`needs` with each item that waits on the same cause as an earlier one folded into it: the earlier card lists it
    under 'folded' ({id, title}), and an answer to that card answers it too (`folded`)."""
    out: list[dict] = []
    got: dict[str, list[str]] = {}
    for n in needs:
        first = next((o for o in out if same_cause(o, n)), None)
        if first is None:
            out.append(n)
            continue
        first.setdefault('folded', []).append({'id': n['id'], 'title': n.get('title', '')})
        if isinstance(first.get('detail'), dict):
            first['detail'] = {**first['detail'], 'notes': [*(first['detail'].get('notes') or []),
                               f"Also waits on this: {n.get('title') or n['id']} ({n['id']}); it reopens with your answer."]}
        got.setdefault(first['id'], []).append(n['id'])
    folded.clear()
    folded.update(got)
    return out
