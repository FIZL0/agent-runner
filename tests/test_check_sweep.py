#!/usr/bin/env python3
"""T311: the tests' helper removes temp roots that suites killed earlier left behind, and never a running suite's.

    python3 tests/test_check_sweep.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import _check
from _check import check, eq, report


def test_sweep():
    print('stale temp roots go, live ones stay')
    tmp = Path(tempfile.mkdtemp(prefix='sweep-'))
    dead = subprocess.Popen([sys.executable, '-c', 'pass'])
    dead.wait()
    roots = {}
    for name, pid, age in (('dead', dead.pid, 0), ('live', os.getpid(), 0), ('legacy-new', None, 0),
                           ('legacy-old', None, 7 * 3600), ('old-live', os.getpid(), 2 * 86400)):
        p = tmp / f'agent-runner-test-{name}'
        (p / 'sub').mkdir(parents=True)
        (p / 'sub' / 'f').write_text('x')
        if pid:
            (p / _check._OWNER).write_text(str(pid))
        t = time.time() - age
        os.utime(p, (t, t))
        roots[name] = p
    other = tmp / 'someone-else'
    other.mkdir()
    os.utime(other, (0, 0))
    cfg_old, cfg_new = tmp / 'agent-runner-test-gitconfigold', tmp / 'agent-runner-test-gitconfignew'
    for f in (cfg_old, cfg_new):
        f.write_text('[user]\n')
    os.utime(cfg_old, (0, 0))
    eq(_check._sweep_stale_roots(tmp), 4, 'four removed')
    eq(sorted(p.name for p in tmp.iterdir()),
       sorted(['agent-runner-test-live', 'agent-runner-test-legacy-new', 'someone-else', cfg_new.name]),
       'a dead suite\'s, an old one\'s and an old git config go; a running suite\'s and others\' stay')
    check((_check.TMP_ROOT / _check._OWNER).read_text() == str(os.getpid()), 'this suite marks its own root')


if __name__ == '__main__':
    sys.exit(report([test_sweep]))
