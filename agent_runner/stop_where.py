"""B966: `agent-runner stop` outside a git repository: find the run that is up on this device."""
from __future__ import annotations

import os
import sys

from agent_runner.config import shown_cmd


def runs_up(projects: list[dict]) -> list[dict]:
    """The projects (from `device_sessions`) whose run is up."""
    return [p for p in projects if (p.get('run') or {}).get('up')]


def pick_run_up(projects: list[dict], name: str = '') -> tuple[dict | None, str]:
    """The project to stop: the one run up, or the one `name` names; else (None, why not)."""
    up = runs_up(projects)
    if name:
        hit = [p for p in up if name in (p['name'], str(p['root']))]
        return (hit[0], '') if hit else (None, f'no run of {name} is up: {shown_cmd()} list shows them')
    if not up:
        return None, 'no run is up on this device'
    if len(up) > 1:
        names = '\n'.join(f'  {p["name"]}  ({p["root"]})' for p in up)
        return None, (f'{len(up)} runs are up; name the one to stop: {shown_cmd()} stop <project>\n{names}')
    return up[0], ''


def enter_run(projects: list[dict], name: str = '') -> bool:
    """chdir to the run's main checkout, or print why not and return False."""
    p, why = pick_run_up(projects, name)
    if not p:
        print(why, file=sys.stderr)
        return False
    os.chdir(p['root'])
    print(f'stopping the run of {p["name"]} ({p["root"]})')
    return True


def enter(name: str, sessions) -> bool:
    """`stop [project]`: init() on the run to stop; outside a repository (or named), the run that is up."""
    from agent_runner.state import init, try_init
    if (name or not try_init()) and not enter_run(sessions(), name):
        return False
    init()
    return True
