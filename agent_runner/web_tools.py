"""F725: the Tools page's Machines: this machine's name and, for each SSH device, the ssh host that reaches it
(e.g. ryha as omarchy-desktop), so a control session asked about a project on another machine knows where to look."""
from __future__ import annotations

import socket


def here() -> str:
    """This machine's name, short (no domain)."""
    try:
        return socket.gethostname().split('.')[0]
    except OSError:
        return ''


def ssh_host(dev: dict) -> str:
    """What to give `ssh` to reach an SSH device: its ~/.ssh/config alias, else user@host (with ' -p PORT' when not 22)."""
    if dev.get('kind') != 'ssh':
        return ''
    if dev.get('alias'):
        return dev['alias']
    host = dev.get('host') or ''
    if not host:
        return ''
    port = str(dev.get('port') or 22)
    return f"{dev['user'] + '@' if dev.get('user') else ''}{host}" + ('' if port == '22' else f' -p {port}')


def machines(tools: list[dict]) -> list[dict]:
    """This machine first, then each SSH device: {name, ssh, here}."""
    out = [{'name': here() or 'this machine', 'ssh': '', 'here': True}]
    for t in tools:
        if t.get('source') == 'device' and t.get('kind') == 'ssh':
            h = ssh_host(t)
            if h:
                out.append({'name': t.get('label') or t.get('name', ''), 'ssh': h, 'here': False})
    return out


def line(ms: list[dict]) -> str:
    """One line for a brief or a status: 'Machines: ryha (this machine); box as ssh omarchy-desktop'."""
    parts = [f"{m['name']} (this machine)" if m['here'] else f"{m['name']} as ssh {m['ssh']}" for m in ms]
    return 'Machines: ' + '; '.join(parts)
