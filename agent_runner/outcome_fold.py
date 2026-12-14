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
