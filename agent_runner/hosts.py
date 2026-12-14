"""F770: find another machine's projects by itself.

`hosts scan [SSH_HOST]` lists, over ssh, the */.runner folders under ~/repos and ~ on that host (or on every ssh
host already in the hosts list) and adds each project with its absolute path on that machine; entries already
recorded are kept as they are. The run scans each known ssh host once a day (daily_tick). A `hosts add --path`
starting with ~ is filled in with the remote home, not this machine's.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Callable

# One line per project folder, then the remote home and host name.
SCAN_SH = ('for d in "$HOME"/repos/*/.runner "$HOME"/*/.runner; do [ -d "$d" ] && dirname "$d"; done; '
           'echo "HOME=$HOME"; echo "HOST=$(hostname)"')
DAY = 86400


def ssh_run(host: str, script: str) -> str:
    """The remote script's stdout; raises on a failed ssh."""
    r = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', host, script],
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(f'ssh {host} failed (exit {r.returncode}): {r.stderr.strip()[:200]}')
    return r.stdout


def known_hosts(d: dict) -> list[str]:
    return sorted({v['ssh'] for v in d.values() if v.get('ssh')})


def remote_home(host: str, run: Callable[[str, str], str] = ssh_run) -> str:
    return run(host, 'echo "$HOME"').strip()


def resolve_path(host: str, p: str, run: Callable[[str, str], str] = ssh_run) -> str:
    """~ or ~/x resolved on the remote host; any other path as given."""
    if not host or not (p == '~' or p.startswith('~/')):
        return p
    home = remote_home(host, run).rstrip('/')
    return home + p[1:] if home else p


def scan(host: str, d: dict, run: Callable[[str, str], str] = ssh_run) -> list[str]:
    """Add the projects found on `host` to `d` (in place); the names added. Existing entries are kept."""
    home = machine = ''
    found = []
    for ln in run(host, SCAN_SH).splitlines():
        ln = ln.strip()
        if ln.startswith('HOME='):
            home = ln[5:]
        elif ln.startswith('HOST='):
            machine = ln[5:]
        elif ln.startswith('/'):
            found.append(ln.rstrip('/'))
    added = []
    for p in dict.fromkeys(found):
        if p == home:
            continue
        name = p.rsplit('/', 1)[-1]
        if name in d:
            continue
        d[name] = {'ssh': host, 'path': p, **({'machine': machine} if machine else {})}
        added.append(name)
    return added


def main(argv: list[str]) -> int:
    from agent_runner import project_hosts as ph
    d = ph.load()
    hosts = argv[:1] or known_hosts(d)
    if not hosts:
        print('hosts scan: no ssh host known; give one: hosts scan SSH_HOST')
        return 2
    rc = 0
    for h in hosts:
        try:
            added = scan(h, d)
        except Exception as e:  # noqa: BLE001
            print(f'hosts scan {h}: {e}')
            rc = 1
            continue
        print(f'{h}: ' + (f'added {", ".join(added)}' if added else 'nothing new'))
    ph.save(d)
    return rc


def daily_tick(stamp: Path, log: Callable[[str], None] = print,
               run: Callable[[str, str], str] = ssh_run, now: float | None = None) -> None:
    """Scan every known ssh host, at most once a day; never raises."""
    from agent_runner import project_hosts as ph
    now = time.time() if now is None else now
    try:
        last = json.loads(stamp.read_text()).get('at', 0)
    except (OSError, ValueError, AttributeError):
        last = 0
    if now - last < DAY:
        return
    try:
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps({'at': now}))
        d = ph.load()
        for h in known_hosts(d):
            try:
                if added := scan(h, d, run):
                    log(f'hosts scan {h}: added {", ".join(added)}')
            except Exception as e:  # noqa: BLE001
                log(f'hosts scan {h}: {e}')
        ph.save(d)
    except Exception as e:  # noqa: BLE001
        log(f'hosts scan: {e}')
