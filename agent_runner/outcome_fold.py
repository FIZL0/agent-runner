"""F793: Needs you items that wait on the same cause are one card (split out of outcome_triage)."""
from __future__ import annotations

import re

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


# --- B1191: one card per device for tool-, until-tool: and a BLOCKED ask to get the device back --------------------

_GET_BACK = re.compile(r'\b(turn on|switch on|power on|connect|reconnect|plug in|plug|wake|unlock|boot)\b', re.I)


def device_of(n: dict, devices: dict[str, str]) -> str:
    """The device a Needs you item waits on: NAME of tool-NAME or until-tool:NAME, or for a BLOCKED ask the one device
    named (whole word, any case) before its reason beside a word for getting it back; '' when none."""
    i = str(n.get('id') or '')
    for p in ('tool-', 'until-tool:'):
        if i.startswith(p) and i[len(p):] in devices:
            return i[len(p):]
    if n.get('label') != 'BLOCKED' or n.get('options') or not devices:
        return ''
    t = re.sub(r'^\s*[A-Z]+:\s*', '', str(n.get('what') or n.get('ask') or ''))
    t = re.split(r';|\s[-\u2013\u2014]\s|https?://|,\s*so\b|\bso that\b|\bbecause\b', t, maxsplit=1)[0]
    if not _GET_BACK.search(t):
        return ''
    hit = {name for name, lab in devices.items()
           if any(w and re.search(rf'(?<!\w){re.escape(w)}(?!\w)', t, re.I) for w in (name, lab))}
    return hit.pop() if len(hit) == 1 else ''


def _is_auto(n: dict) -> bool:
    return str(n.get('id') or '').startswith(('tool-', 'until-'))


_fold_unfolded = fold_same_cause


def fold_same_cause(needs: list[dict], devices: dict[str, str] | None = None) -> list[dict]:  # noqa: F811
    """The F793 fold, then items that wait on the same device are one card: a task's own ask leads it (only it has
    answer buttons), else the tool- item; folded lists the rest. `devices` is {name: label}."""
    out = _fold_unfolded(needs)
    if not devices:
        return out
    groups: dict[str, list[dict]] = {}
    for n in out:
        d = device_of(n, devices)
        if d:
            groups.setdefault(d, []).append(n)
    drop: set[int] = set()
    for d, ns in groups.items():
        if len(ns) < 2:
            continue
        lead = (next((n for n in ns if not _is_auto(n)), None)
                or next((n for n in ns if str(n.get('id')).startswith('tool-')), ns[0]))
        for n in ns:
            if n is lead:
                continue
            lead.setdefault('folded', []).append({'id': n['id'], 'title': n.get('title', '')})
            lead['folded'].extend(n.get('folded') or [])
            if not _is_auto(n):
                folded.setdefault(lead['id'], []).append(n['id'])
            folded.setdefault(lead['id'], []).extend(folded.pop(n['id'], []))
            drop.add(id(n))
        if lead['id'] in folded:
            folded[lead['id']] = [x for x in folded[lead['id']] if not x.startswith(('tool-', 'until-'))]
            if not folded[lead['id']]:
                del folded[lead['id']]
        if isinstance(lead.get('detail'), dict):
            lead['detail'] = {**lead['detail'], 'notes': [*(lead['detail'].get('notes') or []),
                              f"Also waits on {devices[d]}; those clear by themselves once it is back."]}
    return [n for n in out if id(n) not in drop] if drop else out
