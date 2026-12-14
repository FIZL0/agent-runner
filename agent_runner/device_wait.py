"""B1146: a `BLOCKED:` line that waits for a device the project has a shared tool for ("Plug the iPhone 15 Pro into USB
and unlock it") waits on that tool (`--until tool:NAME`) instead of under Needs you: the until watch reopens it by itself
once the tool's check sees the device again (the check `run wait-for NAME` uses), every task waiting on it alike."""
from __future__ import annotations

import re


def _flat(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def _names(name: str, spec: dict) -> list[str]:
    """What a person may call tool `name`: its name, its label, and its description's lead ("iPhone 15 Pro: ...")."""
    lead = re.split(r'[:(]', spec.get('description') or '', maxsplit=1)[0]
    return [n for n in (_flat(name), _flat(spec.get('label', '')), _flat(lead) if len(lead) <= 40 else '') if len(n) >= 4]


def device_tool(why: str, c) -> str | None:
    """The shared tool a `BLOCKED:` line waits for, or None: the one whose name, label or description's lead the line
    says (the longest match wins, so `iphone15` beats `iphone1`); none for another kind of line."""
    if not re.match(r'\s*BLOCKED:', why or ''):
        return None
    from agent_runner import shared_tools
    try:
        specs = shared_tools.specs(c)
    except Exception:  # noqa: BLE001 - no tools read: the line stays a person's
        return None
    body = _flat(re.sub(r'https?://\S+', '', why))
    best, size = None, 0
    for name, spec in specs.items():
        if name == 'memory':
            continue
        for n in _names(name, spec):
            if n in body and len(n) > size:
                best, size = name, len(n)
    return best


def fill_until(a, c) -> str | None:
    """Set `done`'s `--until tool:NAME` for a device wait given with no --until/--after; the tool's name, or None."""
    if not getattr(a, 'blocked', None) or a.until or (a.after or '').strip():
        return None
    if name := device_tool(a.blocked, c):
        a.until = f'tool:{name}'
    return name
