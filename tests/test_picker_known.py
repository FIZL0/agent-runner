#!/usr/bin/env python3
"""F579: bare agent-runner's run picker lists every project Runner Home knows, running or not.

    python3 tests/test_picker_known.py
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import cmds as M  # noqa: E402


def test_registry_running_and_stopped():
    print('F579: a registry with a running and a stopped project lists both, marked')
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        up, off, idle = d / 'upproj', d / 'offproj', d / 'idleproj'
        for p in (up, off, idle):
            p.mkdir()
            (p / 'runner.toml').write_text('', encoding='utf-8')
        cfg = d / 'cfg'
        cfg.mkdir()
        (cfg / 'home.json').write_text(json.dumps({'projects': [str(up), str(off), str(idle)], 'scan': [str(d / 'none')]}))
        runs = {up.resolve(): {'up': True, 'running': {'s1': 'F1'}, 'slots': 2}, off.resolve(): {'up': False},
                idle.resolve(): {'up': True, 'running': {}}}
        info = lambda r: runs[Path(r).resolve()]  # noqa: E731
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME_CONFIG': str(cfg)}):
            known = M.PK.known_projects()
        eq(sorted(p.name for p in known), ['idleproj', 'offproj', 'upproj'], 'Home\'s projects')
        sessions = [{'root': up, 'name': 'upproj', 'run': runs[up.resolve()]}]
        rows = M.picker_rows(sessions, None, info=info, facts=lambda r, run: {}, known=known)
        eq([r['name'] for r in rows], ['idleproj', 'upproj', 'offproj'], 'every project, the up ones first')
        text = M.picker_text(rows, 0)
        check('running · 2 slots' in text and 'idle' in text and '(not running)' in text, 'each marked', text)
        check('no project uses' not in text, 'no empty hint', text)
        check('no project uses' in M.picker_text([], 0), 'the empty hint stays when none is known')
        eq(M.pick_run(rows, key=iter(['3']).__next__, show=lambda s: None), 2, 'a stopped project can be picked')
        eq(M.launcher_keys(rows[2])[0][0], 's', 'and its launcher offers s to start it')


def test_missing_folder_left_out():
    print('F865d: a known project whose folder no longer exists is left out')
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        kept, gone = d / 'kept', d / 'gone'
        kept.mkdir()
        rows = M.PK.with_known([], [kept, gone], None, lambda r: {'up': False})
        eq([r['name'] for r in rows], ['kept'], 'only the folder that exists')


if __name__ == '__main__':
    raise SystemExit(report([test_registry_running_and_stopped, test_missing_folder_left_out]))
