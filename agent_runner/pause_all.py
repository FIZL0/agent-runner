"""F858b: `pause --all` and `unpause --all`: every run up on this device, from any folder.

Runs are found from `list`'s data (cmds.device_sessions) and changed through Home's own path
(home.run_action 'pause' / 'resume'), which runs `agent-runner pause` in that project; the caller's
own process chain is kept running there (pause_hold.own_key, B1054)."""
from __future__ import annotations

import sys
from pathlib import Path


def targets(projects: list[dict], pause: bool) -> list[Path]:
    """The roots to change: runs up and not paused (pause), or up and paused (unpause)."""
    return [Path(p['root']) for p in projects
            if (p.get('run') or {}).get('up') and bool(p['run'].get('paused')) != pause]


def pause_all(pause: bool, projects=None, act=None, out=sys.stdout) -> int:
    """Pause (or let go on) each run that needs it: one line per run, exit 1 when any failed."""
    if projects is None:
        from agent_runner.cmds import device_sessions
        projects = device_sessions()
    if act is None:
        from agent_runner.home import run_action
        act = run_action
    roots = targets(projects, pause)
    if not roots:
        print('no run to pause on this device' if pause else 'no paused run on this device', file=out)
        return 0
    bad = 0
    for root in roots:
        try:
            r = act(root, 'pause' if pause else 'resume') or {}
        except Exception as e:  # noqa: BLE001 - one run failing never stops the others
            r = {'ok': False, 'out': str(e)}
        if r.get('ok'):
            print(f'{root.name}: {"paused" if pause else "goes on"} ({root})', file=out)
        else:
            bad = 1
            why = ' '.join(str(r.get('out') or 'failed').split())[-200:]
            print(f'{root.name}: failed: {why} ({root})', file=out)
    return bad
