#!/usr/bin/env python3
"""tools/test_since.py: the merge gate picks the suites that cover what changed.

    python3 tests/test_test_since.py          (no network, no agent, about a second)
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check as _check, report


def check(what, ok, extra=''):
    _check(ok, what, extra)

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('test_since', ROOT / 'tools/test_since.py')
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)

# On this repo: merge.py maps to a handful, config.py to all.
merge = ts.pick(['agent_runner/merge.py'], str(ROOT))
check('merge.py picks its suites', merge is not None and 'tests/test_merge.py' in merge, merge)
check('merge.py picks far from all', merge is not None and len(merge) < len(ts.suites(str(ROOT))) / 2, merge)
check('config.py runs all', ts.pick(['agent_runner/config.py'], str(ROOT)) is None)
check('a changed suite runs itself', ts.pick(['tests/test_outline.py'], str(ROOT)) == ['tests/test_outline.py'])
check('an unmapped file runs all', ts.pick(['nowhere/' + 'strange' + '.bin'], str(ROOT)) is None)
check('a plan change runs nothing', ts.pick(['plan/TODO.md'], str(ROOT)) == [])

# In a scratch repo: the diff since base, and the run stops at a failure.
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    (p / 'tests').mkdir()
    (p / 'pkg').mkdir()
    (p / 'pkg/a.py').write_text('x = 1\n')
    (p / 'pkg/b.py').write_text('y = 1\n')
    (p / 'tests/test_a.py').write_text('# from pkg import a\n')
    (p / 'tests/test_b.py').write_text('import sys\nsys.exit(1)  # pkg/b.py\n')

    def git(*a):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=d,
                              capture_output=True, text=True, check=True).stdout
    git('init', '-q')
    git('add', '.')
    git('commit', '-qm', 'base')
    base = git('rev-parse', 'HEAD').strip()
    (p / 'pkg/a.py').write_text('x = 2\n')
    git('commit', '-qam', 'a')

    def run(*a):
        return subprocess.run([sys.executable, str(ROOT / 'tools/test_since.py'), *a], cwd=d,
                              capture_output=True, text=True)
    r = run(base, '--list')
    check('lists the suite for a.py', r.stdout.split() == ['tests/test_a.py'], r.stdout + r.stderr)
    check('runs it and passes', run(base).returncode == 0)
    (p / 'pkg/b.py').write_text('y = 2\n')
    git('commit', '-qam', 'b')
    r = run(base)
    check('a failing suite fails the gate', r.returncode == 1, r.stdout)
    check('a bad base runs all', run('nosuchref', '--list').stdout.strip() == 'ALL')

sys.exit(report([]))
