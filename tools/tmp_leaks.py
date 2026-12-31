#!/usr/bin/env python3
"""T300: find which test suites leave folders behind in the temp folder.

Runs each suite with TMPDIR (TEMP, TMP) set to a fresh folder of its own, then lists what is
left in it once the suite has ended: a suite that imports tests/_check.py keeps its own
folders under TMP_ROOT and removes them at exit, so anything left is a leak (a suite that
never imports _check, or a child process started with a stripped env). The folder is
removed afterwards, so the check itself leaks nothing.

    python3 tools/tmp_leaks.py [tests/test_x.py ...]   (default: every suite)
Exit 1 when any suite leaked.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def leaks(suite, timeout=900):
    """What `suite` leaves in a temp folder of its own: (names left, exit code)."""
    tmp = tempfile.mkdtemp(prefix='tmp-leaks-')
    try:
        env = {**os.environ, 'TMPDIR': tmp, 'TEMP': tmp, 'TMP': tmp}
        try:
            code = subprocess.run([sys.executable, str(suite)], cwd=str(ROOT), env=env, timeout=timeout,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
        return sorted(os.listdir(tmp)), code
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    suites = [Path(a) for a in argv] or sorted((ROOT / 'tests').glob('test_*.py'))
    bad = 0
    for s in suites:
        left, code = leaks(s)
        if left:
            bad += 1
            print(f'{s.name}: {len(left)} left (exit {code}): {", ".join(left[:6])}', flush=True)
    print(f'{bad} of {len(suites)} suites leaked')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
