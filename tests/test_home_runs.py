#!/usr/bin/env python3
"""F546: a run starting in a project lists it on Runner Home, so Home's one page shows every run on this device.

    python3 tests/test_home_runs.py        (a temp config folder; under a second)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

TMP = Path(tempfile.mkdtemp(prefix='f546-'))
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(TMP / 'cfg')
from agent_runner import home as H  # noqa: E402


def two_runs_on_one_page():
    a, b = TMP / 'alpha', TMP / 'beta'
    for p in (a, b):
        p.mkdir()
        (p / 'runner.toml').write_text('', encoding='utf-8')
    reg = H.load_registry()
    reg['scan'] = [str(TMP / 'none')]
    H.save_registry(reg)
    check(H.note_run(a) and H.note_run(b), 'both runs are added')
    check(not H.note_run(a), 'a listed project is not added twice')
    eq(H.load_registry()['projects'].count(str(a.resolve())), 1, 'listed once')
    info = {a.resolve(): {'up': True, 'running': {1: 'F1'}}, b.resolve(): {'up': True, 'running': {1: 'B2', 2: 'C3'}}}
    row = lambda k, r: H.project_row(k, r, info=lambda root: info[root], facts=lambda root, run: {'link': True},
                                     needs=lambda root: (2 if root == a.resolve() else 0, []), plan=lambda root: {})
    rows = {r['name']: r for r in H.project_rows(row=row)}
    eq(sorted(rows), ['alpha', 'beta'], 'two runs on one page')
    eq(rows['alpha']['running'], ['F1'], "alpha's running task")
    eq(rows['beta']['running'], ['B2', 'C3'], "beta's running tasks")
    eq(rows['alpha']['needs'], 2, "alpha's needs-you count")
    check(rows['beta']['page'].startswith('p/'), "a link to beta's run page", rows['beta']['page'])
    H.remove_project(str(b))
    reg = H.load_registry()
    reg['hidden'].append(str(b.resolve()))
    H.save_registry(reg)
    check(not H.note_run(b), 'a project the person removed from Home is not listed again')


if __name__ == '__main__':
    sys.exit(report([two_runs_on_one_page]))
