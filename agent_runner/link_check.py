"""F865c: does the launcher's other-devices link's host name resolve on this machine?

Looked up once per launch on a daemon thread with a short time limit, so the launcher's key loop and its
2 s redraws never wait on DNS; `note` only reads what the lookup found so far."""
from __future__ import annotations

import ipaddress
import socket
import threading
import time
from urllib.parse import urlsplit

TIMEOUT = 2.0
ON = 'on'  # row['link_check'] before its lookup starts: set by the launcher when drawn to a terminal
RESOLVE = socket.getaddrinfo  # tests put a stub here
LOCAL = {'localhost', '127.0.0.1', '::1'}


def host_of(link: str) -> str:
    """The link's host name worth looking up; '' for none, localhost or a bare IP address."""
    try:
        host = urlsplit(link or '').hostname or ''
    except ValueError:
        return ''
    if not host or host in LOCAL:
        return ''
    try:
        ipaddress.ip_address(host)
        return ''
    except ValueError:
        return host


class Lookup:
    """One host name's lookup, started at once on a daemon thread; `state` is 'wait', 'ok', 'fail' or 'slow'."""

    def __init__(self, host: str, resolve=socket.getaddrinfo, timeout: float = TIMEOUT, clock=time.monotonic):
        self.host, self.timeout, self.clock, self.result = host, timeout, clock, None
        self.start = clock()

        def run():
            try:
                resolve(host, None)
                self.result = 'ok'
            except (OSError, UnicodeError, ValueError):
                self.result = 'fail'
        threading.Thread(target=run, daemon=True).start()

    def state(self) -> str:
        if self.result:
            return self.result
        return 'slow' if self.clock() - self.start >= self.timeout else 'wait'


def start(row: dict, resolve=None, timeout: float = TIMEOUT) -> None:
    """Start the lookup for `row`'s link once, only once the launcher set ON: again only when the link's host changes."""
    host, old = host_of(row.get('link', '')), row.get('link_check')
    if host and (old == ON or isinstance(old, Lookup) and old.host != host):
        row['link_check'] = Lookup(host, resolve or RESOLVE, timeout)


def note(row: dict) -> str:
    """Called on each redraw: the one dim line beside the link: what the lookup found wrong, '' while it is fine or still going."""
    start(row)  # the first redraw starts it; later ones only read it
    if not isinstance(look := row.get('link_check'), Lookup) or look.host != host_of(row.get('link', '')):
        return ''
    return {'fail': f'{look.host} does not resolve on this machine; other devices may not either',
            'slow': f'{look.host} did not resolve within {look.timeout:g} s on this machine'}.get(look.state(), '')
