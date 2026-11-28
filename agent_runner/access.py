"""F525a: the sign-in mode, who may open the run page, asked once at first setup (on the run page or at the first
`run` in a terminal, whichever answers first) and kept in .runner/access.json:

    everyone   anyone on the network (the page's key, or a trusted network, as before)
    here       only this machine (localhost)
    invited    invited devices only: the page's key (a passkey sign-in or a paired device gets it), never keyless

Until it is chosen, [run] web_open alone decides as before, and `mode` reports `here`, the question's default. A request from this machine itself is always let in by the mode (the key
check still applies). `lets_in` is checked on every request."""
from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path

MODES = ('everyone', 'here', 'invited')
DEFAULT = 'here'
FILE = 'access.json'
WORDS = {'everyone': 'anyone on the network', 'here': 'only this machine', 'invited': 'invited devices only'}


def path(root: Path) -> Path:
    return Path(root) / '.runner' / FILE


def _read(root: Path) -> dict:
    try:
        got = json.loads(path(root).read_text())
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError, TypeError):  # TypeError: no real root (a test's stand-in config)
        return {}


def chosen(root: Path) -> bool:
    """Has the person answered the question (so neither the page nor the CLI asks it again)?"""
    return _read(root).get('mode') in MODES


def mode(root: Path | None) -> str:
    m = _read(root).get('mode') if root else None
    return m if m in MODES else DEFAULT


def choose(root: Path, m: str) -> None:
    if m not in MODES:
        raise ValueError(f'sign-in mode must be one of {", ".join(MODES)}, not {m!r}')
    f = path(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix('.tmp')
    tmp.write_text(json.dumps({'mode': m}) + '\n')
    os.replace(tmp, f)


def local(addr) -> bool:
    try:
        ip = ipaddress.ip_address(str(addr).split('%')[0])
    except ValueError:
        return False
    return (getattr(ip, 'ipv4_mapped', None) or ip).is_loopback


def lets_in(m: str, client, key: bool, keyless: bool) -> bool:
    """May this request in? `client`: its address (trust.client: behind this machine's proxy, the forwarded one);
    `key`: it has the page's key; `keyless`: a trusted network lets it in with no key."""
    if local(client):
        return key or keyless
    if m == 'here':
        return False
    if m == 'invited':
        return key
    return key or keyless


def question(url: str = '') -> str:
    return 'Who can open the run page' + (f' ({url})' if url else '') + \
        ': anyone on the network, only this machine, or invited devices only? [anyone/Here/invited] '


def answer(a: str) -> str | None:
    a = a.strip().lower()
    return {'': 'here', 'h': 'here', 'here': 'here', 'a': 'everyone', 'anyone': 'everyone', 'everyone': 'everyone',
            'i': 'invited', 'invited': 'invited'}.get(a)


def offer_cli(root: Path, url: str = '', ask=input, say=print) -> str | None:
    """Ask at the first `run` in a terminal (unless the page answered first). The line said; None when not asked."""
    if chosen(root):
        return None
    try:
        while (m := answer(ask(question(url)))) is None:
            say('Answer anyone, here or invited (Enter: here).')
    except (EOFError, KeyboardInterrupt):
        say('')
        return None
    if chosen(root):  # the run page answered while the terminal waited: it settles it
        return None
    choose(root, m)
    return f'the run page{" " + url if url else ""} opens for {WORDS[m]} (Settings can change it)'
