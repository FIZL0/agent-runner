"""F832: Needs you asks that wait on the same missing device or host (a `--recheck host:NAME` or `tool:NAME`) are one
card naming the device and the fix. Each folded task keeps its own recheck, so when the probe finds the device back
the recheck round reopens every one of them (recheck.round_ runs each check once for all)."""
from __future__ import annotations

DEVICE_KINDS = ('host', 'tool')


def device_check(tid: str, of=None) -> str:
    """The first host:/tool: check of task `tid`'s recheck, '' with none."""
    if of is None:
        from agent_runner import recheck
        of = recheck.of
    try:
        cs = of(tid)
    except Exception:  # noqa: BLE001 - no ask file: no device
        return ''
    return next((x for x in cs if x.partition(':')[0] in DEVICE_KINDS), '')


def _name(check: str, label=None) -> str:
    kind, _, value = check.partition(':')
    if kind == 'tool' and label:
        try:
            return label(check) or value
        except Exception:  # noqa: BLE001
            return value
    return value


def fold_by_device(needs: list[dict], of=None, label=None, folded: dict | None = None) -> list[dict]:
    """`needs` with each BLOCKED or CONFIRM item whose recheck waits on the same device folded into the first: it
    lists the rest under 'folded', gets 'device' (the name) and a note naming the device and the fix. `folded`
    ({lead id: [ids]}, the F793 map) learns the folded ids, so answering the card by hand answers them all."""
    groups: dict[str, list[dict]] = {}
    for n in needs:
        if n.get('label') in ('BLOCKED', 'CONFIRM') and not n.get('options') and (k := device_check(n['id'], of)):
            groups.setdefault(k, []).append(n)
    drop: set[int] = set()
    for k, ns in groups.items():
        if len(ns) < 2:
            continue
        lead, name = ns[0], _name(k, label)
        lead['device'] = name
        for n in ns[1:]:
            lead.setdefault('folded', []).append({'id': n['id'], 'title': n.get('title', '')})
            lead['folded'].extend(n.get('folded') or [])
            drop.add(id(n))
            if folded is not None:
                folded.setdefault(lead['id'], []).extend([n['id'], *folded.pop(n['id'], [])])
        if isinstance(lead.get('detail'), dict):
            fix = lead.get('ask') or lead.get('what') or ''
            lead['detail'] = {**lead['detail'], 'notes': [*(lead['detail'].get('notes') or []),
                              f'{len(ns)} tasks wait on {name}: {fix}'.rstrip(': ') +
                              f'. All of them reopen by themselves once {name} is back.']}
    return [n for n in needs if id(n) not in drop] if drop else needs
