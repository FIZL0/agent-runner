#!/usr/bin/env python3
"""F488: [run] usage_limits = false switches the usage caps off: usage at 100% starts tasks with no hold, no
fallback and no ask, status hides the caps, and settings lists the key."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import eq, check, report  # noqa: E402

from agent_runner import cap_hold, config, fallback as FB, loop, state, status  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix='ar-caphold-'))
FULL = {'five_hour': {'utilization': 100}, 'seven_day': {'utilization': 100}}


def run_cfg(on: bool) -> dict:
    return {'usage_limits': on, 'session_max': 90, 'weekly_max': 90}


def test_switch():
    check(cap_hold.limits_on({}), 'default: on')
    check(not cap_hold.limits_on({'usage_limits': False}), 'false: off')
    eq(config.DEFAULTS['run']['usage_limits'], True, 'the default is on')
    check('usage_limits = true' in config.settings_reference('run'), 'settings lists the key')


def test_loop_no_hold():
    old, old_loop = state.C, loop.C
    try:
        for on, want in ((True, True), (False, False)):
            loop.C = state.C = SimpleNamespace(run=run_cfg(on))
            with mock.patch('agent_runner.loop.usage_pct', lambda k: 100), \
                    mock.patch('agent_runner.claude_use.account', lambda c: True):
                eq(loop.capped(False) is not None, want, f'usage_limits={on}: held at 100%')
    finally:
        state.C, loop.C = old, old_loop


def test_status_hidden():
    old = state.C
    st = {'usage': {'five_hour': 100, 'seven_day': 100}}
    try:
        state.C = SimpleNamespace(run=run_cfg(True))
        check(status.cap_held_line(st, 0), 'on: the held line shows')
        state.C = SimpleNamespace(run=run_cfg(False))
        eq(status.cap_held_line(st, 0), '', 'off: no held line')
    finally:
        state.C = old


def test_fallback_no_login_hold():
    logins = TMP / 'logins.json'
    logins.write_text(json.dumps({'logins': [{'name': 'work', 'dir': ''}, {'name': 'home', 'dir': str(TMP / 'h')}]}))
    old = state.C
    try:
        state.C = SimpleNamespace(run=run_cfg(False), notes=lambda n: TMP / n, fallback=[], command='run')
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_LOGINS': str(logins)}), \
                mock.patch('agent_runner.watch.login_usage', lambda d: FULL):
            eq(FB.usage_held_logins(), frozenset(), 'off: no login held by its usage')
            state.C.run = run_cfg(True)
            eq(FB.usage_held_logins(), frozenset({'claude@home'}), 'on: the login at 100% is held')
    finally:
        state.C = old


def test_suspend_at_limit():
    """B904: a slot whose agent sits at 'You've hit your 5-hour limit · resets 4am' is suspended: its session ended,
    its device freed, the card says Suspended until 04:00, and its resume waits for the reset."""
    import datetime as dt
    import time
    from agent_runner import devices, fallback as FB, plat
    notes = TMP / 'notes'
    notes.mkdir(exist_ok=True)
    held = TMP / 'devices' / 'held'
    held.mkdir(parents=True, exist_ok=True)
    (held / 'iphone').write_text(json.dumps({'tid': 'B1', 'root': '/proj'}))
    (held / 'other').write_text(json.dumps({'tid': 'B2', 'root': '/proj'}))
    now = dt.datetime.now().replace(hour=1, minute=0, second=0, microsecond=0).timestamp()
    ended, old = [], state.C
    try:
        state.C = SimpleNamespace(notes=lambda n='': notes / n, root='/proj', run={})
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_DEVICES': str(TMP / 'devices')}), \
                mock.patch.object(FB, 'cap_text', lambda sid: "You've hit your 5-hour limit · resets 4am"), \
                mock.patch('agent_runner.slots.entries', lambda sid, skip_bad=True: []), \
                mock.patch.object(devices, 'project', lambda c: '/proj'), \
                mock.patch.object(plat, 'alive', lambda pid: True), \
                mock.patch.object(plat, 'terminate', ended.append), \
                mock.patch('agent_runner.config.finished_mark', lambda n: None), \
                mock.patch.object(state, 'log', lambda *a, **k: None):
            got = cap_hold.suspend_capped({1: (4242, 'sid-1', 0)}, {1: ('B1', '', set(), set())}, now)
            eq(got, ['B1'], 'the task at the limit is suspended')
            eq(ended, [4242], 'its session is ended (the reap ends what it started)')
            check(not (held / 'iphone').exists(), 'its device is freed')
            check((held / 'other').exists(), "another task's device stays held")
            until = cap_hold.suspended_until('B1', now)
            eq(dt.datetime.fromtimestamp(until).strftime('%H:%M'), '04:00', 'suspended until the reset')
            eq(cap_hold.suspended_slots(now), {'1': ('B1', 'Suspended until 04:00')}, 'the card says so')
            eq(cap_hold.suspend_capped({1: (4242, 'sid-1', 0)}, {1: ('B1', '', set(), set())}, now), [],
               'suspended once')
            eq(cap_hold.suspended_until('B1', until + 1), None, 'after the reset it may resume')
            check(not (notes / 'B1.suspended').exists(), 'the mark is gone after the reset')
    finally:
        state.C = old


def test_suspended_is_queued_to_resume():
    """B904: the ended session's last turn is the limit's API error, so the reap takes it as cut off and queues its
    resume in the slot (the slot's agent is gone; `resume_queued` waits on the mark)."""
    from agent_runner import watch
    limit = {'type': 'assistant', 'isApiErrorMessage': True, 'error': 'rate_limit',
             'message': {'content': [{'type': 'text', 'text': "You've hit your 5-hour limit · resets 4am"}]}}
    with mock.patch.object(watch, 'entries', lambda sid, skip_bad=True: [limit]):
        check(watch.cut_off('sid-1'), 'the reap queues its resume')


if __name__ == '__main__':
    try:
        sys.exit(report([test_switch, test_loop_no_hold, test_status_hidden, test_fallback_no_login_hold,
                         test_suspend_at_limit, test_suspended_is_queued_to_resume]))
    finally:
        shutil.rmtree(TMP, True)
