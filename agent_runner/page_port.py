"""F762: whether a tool's web page port on this machine is already served by something the runner did not start."""
from __future__ import annotations

import re
import socket
import subprocess as sp
from urllib.parse import urlsplit

LOCAL = ('', 'localhost', '127.0.0.1', '::1', '0.0.0.0')


def port_of(page: str) -> int | None:
    """The port of a page on this machine (':8103', 'http://localhost:8103/x'); None for one elsewhere or with no port."""
    page = (page or '').strip()
    if re.fullmatch(r':\d+', page):
        return int(page[1:])
    try:
        u = urlsplit(page)
        if u.scheme in ('http', 'https') and (u.hostname or '') in LOCAL and u.port:
            return u.port
    except ValueError:
        pass
    return None


def answers(port: int, timeout: float = 0.2) -> bool:
    """Whether something listens on `port` here."""
    for host in ('127.0.0.1', '::1'):
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def holder(port: int) -> str:
    """The name of the process that listens on `port`, '' when it cannot be told (no `ss`, or another user's)."""
    try:
        out = sp.run(['ss', '-Hltnp', f'sport = :{port}'], capture_output=True, text=True, timeout=2).stdout
    except (OSError, sp.SubprocessError):
        return ''
    m = re.search(r'users:\(\("([^"]+)"', out)
    return m.group(1) if m else ''


def busy_words(port: int) -> str:
    who = holder(port)
    return f'port {port} is already in use' + (f' by {who}' if who else '')
