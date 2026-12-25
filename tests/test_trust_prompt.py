#!/usr/bin/env python3
"""B1217: hidden slots hung for ever on Claude Code's "Trust this repository? <main checkout>, opened from <slot>"
dialog. The slot's preparation trusts the main checkout too, and the watcher sees the dialog in a slot log.

    python3 tests/test_trust_prompt.py        (a temp folder; well under a second)
"""
from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import slot_prep, trust_prompt


def test_prepare_trusts_main_checkout():
    with tempfile.TemporaryDirectory() as d:
        root, slot = Path(d) / 'repo', Path(d) / 'runs' / 's1'
        seen = []
        agent = mock.Mock(trust=lambda p: seen.append(Path(p)))
        with mock.patch('agent_runner.state.ROOT', root):
            slot_prep.trust(slot, agent, time.monotonic())
        check(slot in seen, 'the slot worktree is trusted', seen)
        check(root in seen, 'the main checkout is trusted too (the dialog asks about the repository)', seen)


def test_watcher_sees_dialog():
    with tempfile.TemporaryDirectory() as d:
        notes = lambda n='': Path(d) / n  # noqa: E731
        log = Path(d) / 'slot1.log'
        with mock.patch('agent_runner.trust_prompt.C', mock.Mock(notes=notes)):
            eq(trust_prompt.waiting(1, 'abc'), False, 'no log: not waiting')
            log.write_text('=== 2026-12-23 B1 session old\n\x1b[1mTrust this repository?\x1b[0m /x, opened from /y\n'
                           '=== 2026-12-23 B2 session abc\nworking...\n', encoding='utf-8')
            eq(trust_prompt.waiting(1, 'abc'), False, 'an older session\'s dialog does not count')
            with open(log, 'a', encoding='utf-8') as f:
                f.write('\x1b[2K\x1b[1mTrust\x1b[1Cthis\x1b[1Crepository?\x1b[0m /home/u/repos/p, opened from /home/u/runs/p/s1\n')
            eq(trust_prompt.waiting(1, 'abc'), True, 'the trust dialog in the slot log is a stuck slot')
    check(trust_prompt.in_text('Do you trust the files in this folder?'), 'the older wording counts too')
    check(not trust_prompt.in_text('I trust this test passes'), 'plain words about trust do not count')


if __name__ == '__main__':
    sys.exit(report([test_prepare_trusts_main_checkout, test_watcher_sees_dialog]))
