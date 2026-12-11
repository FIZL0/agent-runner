"""F770: hosts scan finds another machine's projects over ssh; ~ is resolved on the remote."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import FAILED, check, eq

from agent_runner import hosts, project_hosts as H

CALLS = []


def fake(host, script):
    CALLS.append((host, script))
    if script == 'echo "$HOME"':
        return '/home/ryha\n'
    return '/home/ryha/repos/iFizBox\n/home/ryha/repos/Tool\n/home/ryha/side\n/home/ryha\nHOME=/home/ryha\nHOST=ryha\n'


d = {'iFizBox': {'machine': 'ryha', 'ssh': 'omarchy-desktop', 'path': '~/repos/iFizBox'}}
added = hosts.scan('omarchy-desktop', d, fake)
eq(sorted(added), ['Tool', 'side'], 'finds the new folders, not the home itself')
eq(d['Tool'], {'ssh': 'omarchy-desktop', 'path': '/home/ryha/repos/Tool', 'machine': 'ryha'}, 'remote absolute path')
eq(d['iFizBox']['path'], '~/repos/iFizBox', 'an existing entry is kept')
check('.runner' in CALLS[0][1] and '"$HOME"/repos/*/.runner' in CALLS[0][1], 'looks under ~/repos and ~ on the remote')
eq(hosts.resolve_path('h', '~/x', fake), '/home/ryha/x', '~/x is stored as the remote home path')
eq(hosts.resolve_path('h', '/abs', fake), '/abs', 'an absolute path stays')
eq(hosts.known_hosts(d), ['omarchy-desktop'], 'known ssh hosts')

with tempfile.TemporaryDirectory() as t:
    stamp = Path(t) / 's.json'
    p = H.path()
    H.save({'A': {'ssh': 'hh', 'path': '/x/A'}})
    CALLS.clear()
    hosts.daily_tick(stamp, lambda s: None, fake, now=1_000_000)
    check('Tool' in H.load() and 'A' in H.load(), 'the daily tick adds found projects and keeps old ones')
    n = len(CALLS)
    hosts.daily_tick(stamp, lambda s: None, fake, now=1_000_000 + 3600)
    eq(len(CALLS), n, 'not again within a day')
    hosts.daily_tick(stamp, lambda s: None, fake, now=1_000_000 + 90000)
    check(len(CALLS) > n, 'again after a day')
    p.unlink()

sys.exit(1 if FAILED else 0)
