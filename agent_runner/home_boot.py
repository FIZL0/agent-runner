"""F728: what Runner Home starts when it comes up on this device: each project's restart policy, as Docker's.

Kept in the registry (home.json) as 'restart': {project path: policy}; a project not in it has the default.
  no              never started by Home; it stays off until opened, then look-only (F727)
  always          started every time Home comes up
  unless-stopped  (the default) started when its run was up as the machine went down, not when a person stopped it

A run stopped by a person (`stop`, Home's Stop) says `run stopped` last in its events.jsonl; a run the machine
took down with it never got to say it. A run started again puts back the tasks that were running (their
worktrees are kept)."""
from __future__ import annotations

import json
import os
from pathlib import Path

POLICIES = ('no', 'always', 'unless-stopped')
DEFAULT = 'unless-stopped'


def policy_of(reg: dict, root) -> str:
    p = (reg.get('restart') or {}).get(str(root))
    return p if p in POLICIES else DEFAULT


def set_policy(reg: dict, root, policy: str) -> dict:
    """The registry with `root`'s policy set; the default is not kept, so the file stays small."""
    if policy not in POLICIES:
        raise ValueError(f'restart policy is one of {", ".join(POLICIES)}')
    keep = {k: v for k, v in (reg.get('restart') or {}).items() if k != str(root) and v in POLICIES}
    reg['restart'] = {**keep, **({str(root): policy} if policy != DEFAULT else {})}
    return reg


def last_kind(events: Path) -> str:
    """The kind of the last event in a run's events.jsonl, '' with none."""
    try:
        with open(events, 'rb') as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - 8192))
            tail = fh.read().decode('utf-8', errors='replace').splitlines()
    except OSError:
        return ''
    for line in reversed(tail):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get('kind'):
            return str(d['kind'])
    return ''


def events_file(root: Path) -> Path | None:
    try:
        from agent_runner.config import Config
        return Config(root).notes('events.jsonl')
    except (OSError, SystemExit, ValueError, KeyError, TypeError):
        return None


def was_up(root: Path, events=events_file) -> bool:
    """Was the run of `root` up when it last went down without a person stopping it?"""
    from agent_runner.state import EV_STOPPED
    f = events(root)
    kind = last_kind(f) if f else ''
    return bool(kind) and kind != EV_STOPPED


def to_start(reg: dict, roots: list, info, events=events_file) -> list:
    """The projects Home starts as it comes up: by policy, and only those whose run is not up already."""
    out = []
    for root in roots:
        pol = policy_of(reg, root)
        if pol == 'no' or (info(root) or {}).get('up'):
            continue
        if pol == 'always' or was_up(Path(root), events):
            out.append(root)
    return out


def start_on_boot(reg: dict, roots: list, info, act, log=print, events=events_file) -> list:
    """Start each project `to_start` names with `act(root, 'start')`; returns those started."""
    started = []
    for root in to_start(reg, roots, info, events):
        try:
            r = act(root, 'start') or {}
        except Exception as e:  # one project that fails does not keep the others down
            r = {'ok': False, 'out': str(e)}
        log(f'Runner Home: {"started" if r.get("ok") else "could not start"} {root} on boot'
            + ('' if r.get('ok') else f': {r.get("out", "")}'))
        if r.get('ok'):
            started.append(root)
    return started
