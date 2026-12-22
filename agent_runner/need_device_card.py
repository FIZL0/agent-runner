"""F836: one Needs you card per missing device. After the B1191 and F832 folds, every card that waits on the same
device (its 'device') is one card titled 'Connect <device>: N tasks wait', with the tasks listed inside; a BLOCKED
or CONFIRM item with no answer buttons that names that device (a by-hand check on it) joins the card too. The push
for it goes once per device (`device_hashes`), not once per task."""
from __future__ import annotations

import re


def _names(n: dict) -> str:
    return ' '.join(str(n.get(k) or '') for k in ('title', 'what', 'ask'))


def _named(n: dict, devices: dict[str, str]) -> str:
    """The one device (its label) item `n` names, whole word, any case; '' for none or several."""
    t = _names(n)
    hit = {lab for name, lab in devices.items()
           if any(w and re.search(rf'(?<!\w){re.escape(w)}(?!\w)', t, re.I) for w in (name, lab))}
    return hit.pop() if len(hit) == 1 else ''


def _count(n: dict) -> int:
    ids = {str(n.get('id'))} | {str(f.get('id')) for f in n.get('folded') or []}
    return len([i for i in ids if not i.startswith(('tool-', 'until-'))]) or 1


def device_cards(needs: list[dict], devices: dict[str, str] | None = None, folded: dict | None = None) -> list[dict]:
    """`needs` with the cards of one device made one, titled 'Connect <device>: N tasks wait'. `devices` is
    {name: label}: a card with a tool-NAME / until-tool:NAME id, or one folded by device, has a device; a plain
    BLOCKED or CONFIRM naming a device that already has a card joins it. `folded` (the F793 map) learns the ids."""
    devices = devices or {}
    label = {**{k: v for k, v in devices.items()}, **{v: v for v in devices.values()}}
    for n in needs:
        i = str(n.get('id') or '')
        for p in ('tool-', 'until-tool:'):
            if not n.get('device') and i.startswith(p) and i[len(p):] in devices:
                n['device'] = devices[i[len(p):]]
        if n.get('device'):
            n['device'] = label.get(n['device'], n['device'])
    leads: dict[str, dict] = {}
    for n in needs:
        if n.get('device'):
            leads.setdefault(n['device'], n)
    drop: set[int] = set()
    for n in needs:
        d = n.get('device') or (n.get('label') in ('BLOCKED', 'CONFIRM') and not n.get('options')
                                and _named(n, devices)) or ''
        lead = leads.get(d)
        if not lead or lead is n:
            continue
        lead.setdefault('folded', []).append({'id': n['id'], 'title': n.get('title', '')})
        lead['folded'].extend(n.get('folded') or [])
        drop.add(id(n))
        if folded is not None:
            folded.setdefault(lead['id'], []).extend(
                [x for x in [n['id'], *folded.pop(n['id'], [])] if not str(x).startswith(('tool-', 'until-'))])
    out = [n for n in needs if id(n) not in drop]
    for n in out:
        if n.get('device') and n.get('folded'):
            k = _count(n)
            n['title'] = f"Connect {n['device']}: {k} task{'' if k == 1 else 's'} wait{'s' if k == 1 else ''}"
    return out


def device_hashes(snap: dict) -> dict[str, str]:
    """{push hash: device} for the Needs you cards of a snapshot that wait on a device."""
    return {f'need-{n["id"]}': str(n['device']) for n in snap.get('needs') or [] if n.get('id') and n.get('device')}
