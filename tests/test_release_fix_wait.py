#!/usr/bin/env python3
"""B1088: a release's fix-ahead never waits for a task whose merge waits for a release (each waited for the
other for ever: V81 and C94); any other task still waits as before.

    python3 tests/test_release_fix_wait.py          (no repos, instant)
"""
from __future__ import annotations

import sys

from _check import eq, report

from agent_runner import merge as M


def test_release_skips_task_on_release():
    M.FIXING.clear()
    M.ON_RELEASE.clear()
    M.FIXING['C94'] = {'CHANGELOG.md'}
    try:
        eq(M.fixing_ahead_of('V81', {'CHANGELOG.md'}), ['C94'], 'a release waits for a fix ahead in its files')
        eq(M.fixing_ahead_of('T1', {'CHANGELOG.md'}), ['C94'], 'a task waits for a fix ahead in its files')
        eq(M.fixing_ahead_of('V81', {'other.py'}), [], 'other files: no wait')
        M.ON_RELEASE.add('C94')
        eq(M.fixing_ahead_of('V81', {'CHANGELOG.md'}), [], 'the release goes on: C94 waits for it')
        eq(M.fixing_ahead_of('T1', {'CHANGELOG.md'}), ['C94'], 'a task that is no release still waits')
    finally:
        M.FIXING.clear()
        M.ON_RELEASE.clear()


if __name__ == '__main__':
    sys.exit(report([test_release_skips_task_on_release]))
