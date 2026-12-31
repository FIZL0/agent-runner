#!/usr/bin/env python3
"""B1322: a restarted run that adopts a slot whose session already ran `run finish` ends that session, so the next
tick reaps it and merges it as a normal finish, instead of leaving it idle for hours.

    python3 tests/test_adopt_finished.py          (no repo, under a second)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import check, eq, report

from agent_runner import slots as slots_m


def adopt_with(marked: bool) -> list[int]:
    ended = []
    with tempfile.TemporaryDirectory() as d:
        notes = Path(d)
        if marked:
            (notes / 'slot2.end').write_text('{"how": "finish", "text": "did it"}', encoding='utf-8')
        c = SimpleNamespace(notes=lambda name='': notes / name)
        mux = mock.Mock()
        mux.panes.return_value = {'s2': (None, 4242)}
        mux.session_id.return_value = 'sid-1'
        with mock.patch.object(slots_m, 'MUX', mux), mock.patch.object(slots_m, 'C', c), \
                mock.patch.object(slots_m, 'tasks', lambda b: [('F1', 'x', set(), set())]), \
                mock.patch.object(slots_m, 'git', lambda *a, **k: SimpleNamespace(stdout='task/F1\n')), \
                mock.patch.object(slots_m, 'log', lambda *a, **k: None), \
                mock.patch.object(slots_m.plat, 'alive', lambda p: True), \
                mock.patch.object(slots_m.plat, 'terminate', ended.append):
            out = slots_m.adopt('main')
        eq(sorted(out), [2], 'the slot is adopted (its end is reaped and merged on the next tick)')
    return ended


def test_finished_slot_is_ended():
    eq(adopt_with(True), [4242], 'B1322: an adopted session that already finished is ended')


def test_running_slot_is_kept():
    eq(adopt_with(False), [], 'an adopted session still working is left running')


if __name__ == '__main__':
    sys.exit(report([test_finished_slot_is_ended, test_running_slot_is_kept]))
