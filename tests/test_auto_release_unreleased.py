#!/usr/bin/env python3
"""B998: auto release queues no release while CHANGELOG.md's Unreleased section has no entries.

    python3 tests/test_auto_release_unreleased.py        (a temp repo, a few seconds)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, git, report

from agent_runner import autorelease as A  # noqa: E402
from agent_runner import state as state_m

TODO = "# TODO\n\n### Next\n\n### Parked\n\n### Stretch\n"
TOML = '[run]\ntest = "true"\nremote = false\nmin_free_gb = 0\nauto_release = { every = 2, idle = true }\n'
EMPTY = "# Changelog\n\n## Unreleased\n\n## 0.1.0 (2026-01-01)\n\n- Added: x (F1)\n"
FULL = "# Changelog\n\n## Unreleased\n\n- Fixed: y (B2)\n\n## 0.1.0 (2026-01-01)\n\n- Added: x (F1)\n"


def _changelog(text: str) -> None:
    (state_m.ROOT / 'CHANGELOG.md').write_text(text, encoding='utf-8')
    git(state_m.ROOT, 'commit', '-qam', 'changelog')


def test_parse():
    print('unreleased_entries reads the Unreleased section only')
    eq(A.unreleased_entries(EMPTY), False, 'empty section')
    eq(A.unreleased_entries(FULL), True, 'one entry')
    eq(A.unreleased_entries('# Changelog\n\n## Unreleased\n'), False, 'empty at the end')
    eq(A.unreleased_entries('# Changelog\n\n## 0.1.0\n\n- a\n'), False, 'no Unreleased heading')


def test_empty_skips():
    print('idle and by count: nothing under Unreleased queues no release')
    _changelog(EMPTY)
    with mock.patch.object(A, 'landed_since_release', lambda b: ['T1', 'T2', 'T3']):
        eq(A.auto_release('main', idle=True), '', 'idle: none')
        A.AUTO_RELEASE_SEEN[0] = None
        eq(A.auto_release('main'), '', 'count: none')


def test_entries_queue():
    print('an entry under Unreleased queues it')
    _changelog(FULL)
    with mock.patch.object(A, 'landed_since_release', lambda b: ['T1']):
        check(A.auto_release('main', idle=True), 'idle: queued')


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix='ar-unrel-'))
    os.environ['AGENT_RUNNER_DEVICES'] = str(tmp / 'devices')
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    for n, text in (('plan/TODO.md', TODO), ('plan/DONE.md', '# DONE\n'), ('runner.toml', TOML),
                    ('.gitignore', '.runner/\n'), ('CHANGELOG.md', FULL)):
        (repo / n).write_text(text, encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    os.environ['AGENT_RUNNER_REPO'] = str(repo)
    state_m.init(repo)
    return report([test_parse, test_empty_skips, test_entries_queue])


if __name__ == '__main__':
    sys.exit(main())
