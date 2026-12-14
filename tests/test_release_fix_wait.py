#!/usr/bin/env python3
"""B1088: a release's fix-ahead never waits for a task whose merge waits for a release (each waited for the
other for ever: V81 and C94); any other task still waits as before.

    python3 tests/test_release_fix_wait.py          (no repos, instant)
"""
from __future__ import annotations

import sys
import threading

from _check import check, eq, report

from agent_runner import merge_wait as MW


def test_release_skips_task_on_release():
    fixing = {'C94': {'CHANGELOG.md'}}
    MW.ON_RELEASE.clear()
    eq(MW.fixing_ahead_of('V81', {'CHANGELOG.md'}, fixing), ['C94'], 'a release waits for a fix ahead in its files')
    eq(MW.fixing_ahead_of('T1', {'CHANGELOG.md'}, fixing), ['C94'], 'a task waits for a fix ahead in its files')
    eq(MW.fixing_ahead_of('V81', {'other.py'}, fixing), [], 'other files: no wait')
    lock = threading.Condition()
    with MW.on_release('C94', lock):
        eq(MW.fixing_ahead_of('V81', {'CHANGELOG.md'}, fixing), [], 'the release goes on: C94 waits for it')
        eq(MW.fixing_ahead_of('T1', {'CHANGELOG.md'}, fixing), ['C94'], 'a task that is no release still waits')
    check('C94' not in MW.ON_RELEASE, 'once C94 no longer waits for the release, the mark goes')


if __name__ == '__main__':
    sys.exit(report([test_release_skips_task_on_release]))
