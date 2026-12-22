#!/usr/bin/env python3
"""B1198: device stop ends a page command that left its keeper's group (it went on after the keeper wrote it
ended), and the lab watch tick reinstalls agent-lab on a new commit even when no lab runs in this process.

    python3 tests/test_lab_refresh.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import types
from pathlib import Path

from _check import check, eq, report

from agent_runner import device_page as DP, plat, watch_upgrade as WU, web_lab  # noqa: E402


def test_stray_stop(tmp: Path) -> None:
    d = tmp / 'page'
    d.mkdir()
    pidf = tmp / 'pid'
    # the command starts a child in a session of its own (as a lab that restarts itself may) and ends
    cmd = (f'{plat.quote(sys.executable)} -c "import subprocess,sys; '
           f'p=subprocess.Popen([sys.executable,\'-c\',\'import time; time.sleep(60)\'], start_new_session=True); '
           f'open(\'{pidf}\',\'w\').write(str(p.pid))"')
    DP.start(d, cmd, tmp)
    end = time.monotonic() + 10
    while not (pidf.is_file() and pidf.read_text()) and time.monotonic() < end:
        time.sleep(0.05)
    pid = int(pidf.read_text())
    end = time.monotonic() + 10
    while DP.state(d) == 'running' and time.monotonic() < end:
        time.sleep(0.05)
    check(plat.alive(pid), 'the stray child runs on')
    check(DP.state(d) != 'running', 'the page reads as not running')
    check(getattr(DP, 'strays', lambda _: [])(d) == [pid], 'the page finds the stray child by its mark')
    DP.stop(d)
    end = time.monotonic() + 5
    while plat.alive(pid) and time.monotonic() < end:
        time.sleep(0.05)
    check(not plat.alive(pid), 'B1198: device stop ends the stray child its start command left')
    if plat.alive(pid):
        os.kill(pid, 9)


def test_stale_old_record(tmp: Path) -> None:
    d = tmp / 'old'
    d.mkdir()
    pidf = tmp / 'pid2'
    cmd = (f'{plat.quote(sys.executable)} -c "import time; open(\'{pidf}\',\'w\').write(\'1\'); time.sleep(60)"'
           ' # agent-lab')
    old = web_lab.lab_rev
    web_lab.lab_rev = lambda: 'aaa'
    try:
        DP.start(d, cmd, tmp)
        rec = json.loads((d / 'run.json').read_text())
        rec.pop('lab_rev', None)  # as a start before B1189 kept it
        (d / 'run.json').write_text(json.dumps(rec))
        check(DP.lab_stale(d), 'B1198: a lab started before its commit was kept counts as old')
    finally:
        web_lab.lab_rev = old
        DP.stop(d)


def test_tick_upgrades() -> None:
    calls = []
    old = (web_lab.upgrade, web_lab.refresh, WU.AUTO_UPGRADE[0], WU.LAB_LOOKED[0])
    web_lab.upgrade = lambda: calls.append('upgrade') or True
    web_lab.refresh = lambda: 0
    WU.AUTO_UPGRADE[0], WU.LAB_LOOKED[0] = True, 0.0
    sh, WU.shutil = WU.shutil, types.SimpleNamespace(which=lambda n: '/bin/' + n)
    try:
        WU.lab_tick()
        end = time.monotonic() + 10
        while WU.LAB_BUSY[0] and time.monotonic() < end:
            time.sleep(0.05)
        eq(calls, ['upgrade'], 'B1198: the tick upgrades agent-lab with no lab running here')
    finally:
        web_lab.upgrade, web_lab.refresh, WU.AUTO_UPGRADE[0], WU.LAB_LOOKED[0] = old
        WU.shutil = sh


def main() -> int:
    def stray() -> None:
        with tempfile.TemporaryDirectory() as t:
            test_stray_stop(Path(t))
            test_stale_old_record(Path(t))
    return report([stray, test_tick_upgrades])


if __name__ == '__main__':
    sys.exit(main())
