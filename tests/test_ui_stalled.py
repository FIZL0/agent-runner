#!/usr/bin/env python3
"""B1136: a stalled run (slots idle, tasks ready, none started) says why on the run page: here every ready task was
tried once this run, and a Retry control puts them back in the run's pool.

    python3 tests/test_ui_stalled.py        (a temp repo, no agent, no network)
"""
from __future__ import annotations
import json
from pathlib import Path
from _check import check, eq, report
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from _ui_model import in_tmp, NOW, fake_run  # noqa: E402


def idle_tried(tried: list) -> None:
    """STATE of an up run: 2 slots, none running or merging, `tried` tried this run."""
    S.C.notes('STATE').write_text(json.dumps({'state': '2 slots', 'slots': 2, 'running': {}, 'merging': [],
                                              'tried': tried}), encoding='utf-8')


@in_tmp
def test_stalled_says_why(tmp: Path) -> None:
    fake_run(tmp)
    idle_tried(['F1', 'R8', 'T7'])  # F1 the one ready task (B2 waits on it)
    U.snapshot(up=True, now=NOW - 120, links={})  # B1238: the gap began two minutes ago
    snap = U.snapshot(up=True, now=NOW, links={})
    eq(snap['run']['say'], 'Stalled', 'the pill says Stalled')
    why = snap.get('stalled') or {}
    eq(why.get('ids'), ['F1', 'T7'], 'the tried ready tasks named')
    check('tried once this run' in why.get('words', ''), f'the reason in words: {why!r}')
    eq(why.get('act'), 'retry_tried', 'with the control that retries them')
    check(any(c['key'] == 'retry_tried' for c in snap['controls']), 'retry_tried is a run control')


@in_tmp
def test_gap_starting(tmp: Path) -> None:
    """B1238: a few seconds between workers ending and new ones starting is a handoff, not a stall."""
    fake_run(tmp)
    idle_tried([])
    U.snapshot(up=True, now=NOW - 5, links={})
    run = U.snapshot(up=True, now=NOW, links={})['run']
    eq((run['say'], run['tone']), ('Starting…', 'ok'), 'a short gap says Starting…')
    run = U.snapshot(up=True, now=NOW + 70, links={})['run']
    eq((run['say'], run['tone']), ('Stalled', 'warn'), 'past the delay it says Stalled')


@in_tmp
def test_not_stalled_by_tried(tmp: Path) -> None:
    fake_run(tmp)
    idle_tried([])
    eq(U.snapshot(up=True, now=NOW, links={}).get('stalled'), {}, 'no tried task: no such reason')


@in_tmp
def test_retry_tick(tmp: Path) -> None:
    fake_run(tmp)
    from agent_runner import retry_tried
    tried = {'F1', 'B2'}
    eq(retry_tried.tick(tried), [], 'nothing asked: nothing changes')
    eq(tried, {'F1', 'B2'}, 'tried kept')
    retry_tried.ask_path().write_text('all\n', encoding='utf-8')
    said = []
    eq(retry_tried.tick(tried, said.append), ['B2', 'F1'], 'asked: every tried task back')
    eq(tried, set(), 'the run set emptied in place')
    check(not retry_tried.ask_path().exists() and said, 'the mark taken away, and logged')
    from agent_runner.ui_model_controls import control_argv
    eq(control_argv('retry_tried'), ['retry'], 'the control runs `retry`')


import sys
sys.exit(report((test_stalled_says_why, test_gap_starting, test_not_stalled_by_tried, test_retry_tick)))
