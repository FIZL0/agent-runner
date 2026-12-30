#!/usr/bin/env python3
"""F531: ready tasks on the same code file are combined into one session: the grouping and the brief.

    python3 tests/test_combine_tasks.py        (no network; under a second)
"""
from __future__ import annotations

from _check import check, eq, has, report

from agent_runner import combine, config

F = 'agent_runner/page/070-talk.logic.js'


def t(tid, files, after=()):
    return (tid, 'Now', set(files), set(after))


def test_group():
    lead = t('F1', [F])
    todo = [lead, t('B2', [F, 'tests/test_talk.py']), t('C3', [F]), t('F4', ['other.py']), t('D5', [F]),
            t('K6', [F]), t('F7', ['agent_runner/page/**']), t('F8', [F], after=['F1'])]
    sizes = {x[0]: 3 for x in todo}

    got = [x[0] for x in combine.group(lead, todo, sizes, 10)]
    eq(got, ['B2', 'C3'], 'three ready build tasks on one file: one session takes all three')
    eq([x[0] for x in combine.group(lead, todo, sizes, 7)], ['B2'], 'past task_size the rest stay separate')
    eq(combine.group(lead, todo, sizes, 0), [], 'task_size 0: no combining')
    eq(combine.group(lead, todo, {**sizes, 'F1': 11}, 10), [], 'a lead past task_size combines with none')
    eq(combine.group(lead, todo, sizes, 10, critical={'F1'}), [], 'a critical lead runs alone')
    eq([x[0] for x in combine.group(lead, todo, sizes, 10, critical={'B2'})], ['C3'], 'a critical task is never a partner')
    eq([x[0] for x in combine.group(lead, todo, sizes, 10, alone={'C3'})], ['B2'], 'an (alone) task is never a partner')
    eq([x[0] for x in combine.group(lead, todo, sizes, 10, free=lambda x: x[0] != 'B2')], ['C3'],
       'a task something else holds back (waiting on a person, tried, busy) is not a partner')
    eq(combine.group(lead, todo, sizes, 10, shared={F}), [], 'a shared file combines nothing')
    eq(combine.group(t('F7', ['agent_runner/page/**']), todo, sizes, 10), [], 'a glob is not a file to combine on')
    eq([x[0] for x in combine.group(t('D9', [F]), todo, sizes, 10)], ['D5'], 'docs tasks combine with docs tasks only')
    eq(combine.kind_group('K6'), '', 'a concept never combines')
    eq(combine.kind_group('V2'), '', 'a release never combines')

    check(combine.on(type('C', (), {'run': {}})()), 'combine_tasks is on by default')
    check(not combine.on(type('C', (), {'run': {'combine_tasks': False}})()), 'combine_tasks false: off')
    check(config.DEFAULTS['run']['combine_tasks'] is True, 'the default is in config')

    b = combine.brief_text('F1', todo[1:3], {'B2': 'BRIEF B2', 'C3': 'BRIEF C3'}, './run')
    has(b, 'B2, C3', 'the brief names the combined tasks')
    has(b, 'B2, C3, F1', 'each in turn, the lead last')
    has(b, 'BRIEF B2', "it carries each partner's brief")
    has(b, './run done <ID>', 'each is done under its own id')
    eq(combine.brief_text('F1', [], {}, './run'), '', 'no partners: nothing added')


def test_partner_done_keeps_slot():
    """B1303: a partner's `done` does not mark the combined session's slot finished; the last task's does."""
    import os
    import tempfile
    from pathlib import Path
    from types import SimpleNamespace
    from agent_runner import done, watch_stop
    mark = Path(tempfile.mkdtemp()) / 'slot1.finished'
    old = done.finished_mark, watch_stop.finished_mark, os.environ.get('AGENT_RUNNER_TASKS')
    done.finished_mark = watch_stop.finished_mark = lambda *a, **k: mark
    os.environ['AGENT_RUNNER_TASKS'] = 'F1,B2'
    try:
        done.finished(None, SimpleNamespace(id='B2', blocked=False))
        check(not mark.exists(), "after the partner's done the slot is not marked finished")
        check(not watch_stop.finished(), 'so the stop hook still gives background commands their grace')
        done.finished(None, SimpleNamespace(id='F1', blocked=True))
        check(mark.exists(), "after the lead's done (blocked counts) every task is settled: the mark is there")
        mark.unlink()
        os.environ.pop('AGENT_RUNNER_TASKS')
        done.finished(None, SimpleNamespace(id='F9', blocked=False))
        check(mark.exists(), 'a single-task session is marked at its done, as before')
    finally:
        done.finished_mark, watch_stop.finished_mark = old[0], old[1]
        os.environ.pop('AGENT_RUNNER_TASKS', None)
        if old[2] is not None:
            os.environ['AGENT_RUNNER_TASKS'] = old[2]


if __name__ == '__main__':
    raise SystemExit(report([test_group, test_partner_done_keeps_slot]))
