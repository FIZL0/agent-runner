"""F525a: the sign-in mode, who may open the run page, asked once at first setup (on the run page or at the first
`run` in a terminal, whichever answers first) and kept for the whole machine in the device file as [access] mode (F590;
a project's runner.local.toml [access] mode or .runner/access.json still wins there):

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


def _project(root: Path) -> dict:
    try:
        got = json.loads(path(root).read_text())
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError, TypeError):  # TypeError: no real root (a test's stand-in config)
        return {}


def _device() -> str | None:
    """F590: the answer kept for this whole machine, [access] mode in the device file."""
    import tomllib
    from agent_runner.device_settings import device_path
    try:
        got = tomllib.loads(device_path().read_text(encoding='utf-8')).get('access')
    except (OSError, ValueError):
        return None
    m = got.get('mode') if isinstance(got, dict) else None
    return m if m in MODES else None


def _local(root: Path) -> str | None:
    """A project's own answer in runner.local.toml ([access] mode), over the device's."""
    import tomllib
    try:
        got = tomllib.loads((Path(root) / 'runner.local.toml').read_text(encoding='utf-8')).get('access')
    except (OSError, ValueError, TypeError):
        return None
    m = got.get('mode') if isinstance(got, dict) else None
    return m if m in MODES else None


def _read(root: Path) -> dict:
    """The mode in force: the project's runner.local.toml or .runner/access.json when set there, else the device's.
    A project's access.json with no device answer yet moves over to the device file (F590), so it is asked once per machine."""
    if root and (m := _local(root)):
        return {'mode': m}
    proj = _project(root) if root else {}
    dev = _device()
    if proj.get('mode') in MODES and dev is None:
        try:
            _write_device(proj['mode'])
            path(root).unlink()
        except OSError:
            pass
        return proj
    if proj.get('mode') in MODES:
        return proj
    return {'mode': dev} if dev else {}


def _write_device(m: str) -> None:
    from agent_runner.device_settings import set_device
    set_device('access.mode', m)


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
    if not f.is_file():  # F590: kept for this machine; a project's own access.json stays its own
        _write_device(m)
        return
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
    return 'Run page' + (f' {url}' if url else '') + ' open to: anyone, here (default) or invited? '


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
