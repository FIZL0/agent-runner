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
    snap = U.snapshot(up=True, now=NOW, links={})
    eq(snap['run']['say'], 'Stalled', 'the pill says Stalled')
    why = snap.get('stalled') or {}
    eq(why.get('ids'), ['F1', 'T7'], 'the tried ready tasks named')
    check('tried once this run' in why.get('words', ''), f'the reason in words: {why!r}')
    eq(why.get('act'), 'retry_tried', 'with the control that retries them')
    check(any(c['key'] == 'retry_tried' for c in snap['controls']), 'retry_tried is a run control')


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


@in_tmp
def test_stalled_by_files(tmp: Path) -> None:
    """B1137: an idle run whose ready tasks wait for files held by a task taken by hand says so, from sched.explain."""
    repo = fake_run(tmp)
    from agent_runner import sched
    from _check import git
    todo = S.C.todo.read_text(encoding='utf-8').replace('| files: run', '| files: a.py')
    S.C.todo.write_text(todo, encoding='utf-8')
    git(repo, 'commit', '-qam', 'T7 names a.py')  # the scheduler reads the plan off the branch
    (S.SLOTS_DIR / 'take-F1' / '.git').mkdir(parents=True)  # F1 (a.py) taken by hand: T7 (a.py) waits for it
    idle_tried([])
    check('F1' in sched.taken(), 'F1 is taken by hand')
    snap = U.snapshot(up=True, now=NOW, links={})
    eq(snap['run']['say'], 'Stalled', 'the pill says Stalled')
    why = snap.get('stalled') or {}
    eq(why.get('ids'), ['T7'], 'the waiting task named')
    check('waits for files' in why.get('words', '') and 'a.py' in why.get('words', ''), f'the reason: {why!r}')
    check(not why.get('act'), 'no Retry control for a wait on files')


import sys
sys.exit(report((test_stalled_says_why, test_not_stalled_by_tried, test_retry_tick, test_stalled_by_files)))
