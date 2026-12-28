#!/usr/bin/env python3
"""F823a: spare limit, when to queue: every rule with a fake clock and fake usage, two idle projects on one login,
a reset passing mid-run, unknown usage, the switch, and what status says.

    python3 tests/test_spare.py        (no network; a few seconds of git)
"""
from __future__ import annotations

import datetime as dt
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import check, eq, git, has, report

from agent_runner import config as CF, config_settings as CFS, plan as P, spare as SP, state as S, status  # noqa: E402

NOW = 2_000_000_000.0
CAPS = {'weekly_max': 90, 'session_max': 90}


def iso(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def use(week=50.0, left_h=5.0, session=10.0, now=NOW):
    u = {'seven_day': {'utilization': week, 'resets_at': iso(now + left_h * 3600)}}
    if session is not None:
        u['five_hour'] = {'utilization': session, 'resets_at': iso(now + 3600)}
    return u


def project(tmp: Path, on: bool = True, lines=()) -> Path:
    repo = Path(tempfile.mkdtemp(dir=tmp))
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n' + ''.join(f'{l}\n' for l in lines), encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n'
                                      f'spare_limit = {"true" if on else "false"}\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    S.init(repo)
    SP.LOOKED[0] = 0.0
    SP.SAID[0] = ''
    return repo


def queue(reading, now=NOW, who='login1') -> str:
    with mock.patch.object(SP, 'login', return_value=who), mock.patch.object(SP, 'reading', return_value=reading):
        return SP.queue('main', now=now)


def spares(repo: Path) -> list[str]:
    ls = P.lines(repo / 'plan/TODO.md')
    return [t for _, _, t, _, i in P.iter_tasks(ls) if SP.tagged(ls[i])]


def test_rules(tmp: Path):
    ok = lambda *a, **k: SP.verdict(*a, **k)[0]  # noqa: E731
    check(ok(use(), NOW - 60, NOW, CAPS), 'all rules hold: queue', SP.verdict(use(), NOW - 60, NOW, CAPS))
    eq(SP.verdict(None, None, NOW, CAPS), (False, 'usage unknown'), 'unknown usage: nothing')
    has(SP.verdict(use(), NOW - 3600, NOW, CAPS)[1], r'min old', 'stale usage: nothing')
    check(not ok({'five_hour': {'utilization': 1}}, NOW, NOW, CAPS), 'no weekly window: nothing')
    check(not ok(use(week=None), NOW, NOW, CAPS), 'no weekly %: nothing')
    has(SP.verdict(use(left_h=30), NOW, NOW, CAPS)[1], r'more than 24 h', 'reset more than 24 h away: nothing')
    check(ok(use(left_h=23.9), NOW, NOW, CAPS), 'just inside 24 h: queue')
    has(SP.verdict(use(left_h=-1), NOW, NOW, CAPS)[1], r'has reset', 'reset passed: nothing')
    has(SP.verdict(use(week=90), NOW, NOW, CAPS)[1], r'weekly_max', 'weekly at weekly_max: nothing')
    check(ok(use(week=89), NOW, NOW, CAPS), 'weekly under weekly_max: queue')
    check(not ok(use(week=60), NOW, NOW, {'weekly_max': 60, 'session_max': 90}), 'a lower weekly_max holds')
    has(SP.verdict(use(session=70), NOW, NOW, CAPS)[1], r'session usage 70% is at 70%', 'session at 70%: nothing')
    check(ok(use(session=69), NOW, NOW, CAPS), 'session under 70%: queue')
    check(not ok(use(session=50), NOW, NOW, {'weekly_max': 90, 'session_max': 40}), 'a lower session_max holds')
    check(ok(use(session=None), NOW, NOW, CAPS), 'no live session window: no session use')
    u = use(); u['five_hour'] = {'resets_at': iso(NOW + 60)}
    has(SP.verdict(u, NOW, NOW, CAPS)[1], r'session usage unknown', 'a session window with no %: nothing')
    has(SP.verdict(use(week=89, left_h=23), NOW, NOW, CAPS, busy=['a', '(spare) task R1 in x'])[1], r'2 \(spare\) tasks are open', 'open (spare) tasks at the pace: nothing')
    has(SP.verdict(use(), NOW, NOW, CAPS, proposals=3)[1], r'3 \(spare\) proposals', '3 unanswered proposals: nothing')
    check(ok(use(), NOW, NOW, CAPS, proposals=2), '2 unanswered proposals: queue')
    now = {**CAPS, 'spare_limit': 'now'}  # F829a: no 24 h window
    check(ok(use(left_h=6 * 24), NOW, NOW, now), 'now: 6 days out still queues', SP.verdict(use(left_h=6 * 24), NOW, NOW, now))
    has(SP.verdict(use(left_h=6 * 24, session=70), NOW, NOW, now)[1], r'session usage 70%', 'now: session 70% holds')
    has(SP.verdict(use(left_h=6 * 24, week=90), NOW, NOW, now)[1], r'weekly_max', 'now: weekly_max holds')
    has(SP.verdict(use(week=89, left_h=6 * 24), NOW, NOW, now, busy='(spare) task R1 in x')[1], r'R1 in x is open', 'now, slow pace: one at a time')


def test_pacing(tmp: Path):
    eq(SP.pace(30, 6 * 24), 2, '30% used, 6 days left: 2')
    eq(SP.pace(40, 2), 4, '60% left, 2 h: 4')
    eq(SP.pace(95, 100), 1, 'little left, long to go: 1')
    eq(SP.pace(50, 20), 3, '50% left, 20 h: 3')
    eq(SP.pace(0, 0.01), SP.MAX_OPEN, 'never past MAX_OPEN')
    now = {**CAPS, 'spare_limit': 'now'}
    u = use(week=30, left_h=6 * 24)
    check(SP.verdict(u, NOW, NOW, now, busy=['(spare) task R1'])[0], 'pace 2, one open: queue')
    has(SP.verdict(u, NOW, NOW, now, busy=['a', 'b'])[1], r'2 \(spare\) tasks are open.*allows 2', 'pace 2, two open: hold')
    u = use(week=40, left_h=2)
    check(SP.verdict(u, NOW, NOW, CAPS, busy=['a', 'b', 'c'])[0], 'pace 4, three open: queue')
    check(not SP.verdict(u, NOW, NOW, CAPS, busy=['a', 'b', 'c', 'd'])[0], 'pace 4, four open: hold')
    has(SP.verdict(use(week=40, left_h=2, session=70), NOW, NOW, CAPS)[1], r'session usage 70%', 'session cap holds at any pace')
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}):
        a = project(tmp)
        got = [queue((u, NOW)) for _ in range(5)]
        eq(len([t for t in got if t]), 4, f'four queued at pace 4, not a fifth {got}')
        eq(len(spares(a)), 4, 'four in the plan')
        b = project(tmp)
        eq(queue((u, NOW)), '', 'another project on the login counts the four')


def test_room(tmp: Path):
    from agent_runner import exit_hook, loop, sched, shared_tools
    project(tmp)
    with mock.patch.object(exit_hook, 'busy', return_value=False), mock.patch.object(shared_tools, 'pending', return_value=False):
        room(tmp)


def room(tmp: Path):
    from agent_runner import loop, sched
    r = SimpleNamespace(idle_said=True, once=False, procs={1: 'x'}, waiting=[], running={}, tried=set(), branch='main')
    with mock.patch.object(loop, 'SLOTS', 2), mock.patch.object(sched, 'pick', return_value=None):
        check(SP.room(r), 'a running session and an idle slot: room')
    with mock.patch.object(loop, 'SLOTS', 1), mock.patch.object(sched, 'pick', return_value=None):
        check(not SP.room(r), 'every slot busy: no room')
    with mock.patch.object(loop, 'SLOTS', 2), mock.patch.object(sched, 'pick', return_value='F1'):
        check(not SP.room(r), 'queued work it may start: no room, never preempted')


def test_queue(tmp: Path):
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}), mock.patch.object(SP, 'pace', return_value=1):
        a = project(tmp)
        eq(queue((None, None)), '', 'unknown usage: nothing queued')
        has(status.spare_line(), r'holds off: usage unknown', 'status says why it holds off')
        has(Path(S.C.notes('run.log')).read_text(), r'spare_limit holds off: usage unknown', 'the run log says it')
        tid = queue((use(), NOW))
        check(tid, 'queued when every rule holds', tid)
        eq(spares(a), [tid], 'one (spare) task in the plan')
        has(git(a, 'log', '-1', '--format=%s'), r'spare limit', 'committed')
        has(status.spare_line(), rf'queued {tid} \(weekly resets in 5 h', 'status says why it was queued')
        has(Path(S.C.notes('events.jsonl')).read_text(), r'"spare limit"', 'an event')
        eq(queue((use(), NOW)), '', 'not a second while the first is open')
        has(status.spare_line(), r'is open for this login', 'and status says so')

        print('two idle projects on one login queue only one task between them (at pace 1)')
        b = project(tmp)
        eq(queue((use(), NOW)), '', 'the other project holds off')
        has(status.spare_line(), rf'{tid} in {a.name}', 'naming the first one')
        check(queue((use(), NOW), who='login2'), 'another login has its own')
        c = project(tmp)
        git(a, 'checkout', '-q', 'main')
        (a / 'plan/TODO.md').write_text((a / 'plan/TODO.md').read_text().replace('- [ ]', '- [x]'))
        check(queue((use(), NOW)), 'once the first is done, another project may queue', spares(c))
        del b


def test_reset_mid_run(tmp: Path):
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}):
        project(tmp)
        before = use(left_h=1)
        later = NOW + 2 * 3600
        eq(queue((before, later), now=later), '', 'the old reading past its reset: nothing')
        has(status.spare_line(), r'has reset', 'says the window reset')
        eq(queue((use(left_h=7 * 24, now=later), later), now=later), '', 'the new week: nothing')
        has(status.spare_line(), r'more than 24 h', 'says when')


@mock.patch.object(SP, 'pace', return_value=1)
def test_proposals(tmp: Path, _p=None):
    asked = [f'- [~] **R{i}** {SP.TAG} a proposal — BLOCKED: DECIDE: build it? [Yes / No]' for i in range(1, 4)]
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}):
        project(tmp, lines=asked)
        eq(SP.counts(P.lines(S.ROOT / 'plan/TODO.md')), ('', 3), 'three proposals counted')
        eq(queue((use(), NOW)), '', 'three unanswered proposals: nothing')
        project(tmp, lines=asked[:2])
        check(queue((use(), NOW)), 'two: queue')


@mock.patch.object(SP, 'pace', return_value=1)
def test_blocked_not_on_person(tmp: Path, _p=None):
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}):
        project(tmp, lines=[f'- [~] **R1** {SP.TAG} a proposal — BLOCKED: (after F9) waits'])
        eq(SP.counts(P.lines(S.ROOT / 'plan/TODO.md')), (f'{SP.TAG} task R1', 0), 'blocked on a task is open, not a proposal')
        eq(queue((use(), NOW)), '', 'so nothing is queued')


def test_tick_idle(tmp: Path):
    from agent_runner import audit
    with mock.patch.dict(os.environ, {'XDG_STATE_HOME': str(tmp / 'state')}):
        repo = project(tmp)
        r = SimpleNamespace(idle_said=True, branch='main')
        with mock.patch.object(SP, 'login', return_value='l'), mock.patch.object(SP, 'reading', return_value=(use(now=dt.datetime.now().timestamp()), dt.datetime.now().timestamp())):
            with mock.patch.object(audit, 'idle', return_value=False):
                eq(SP.tick(r), '', 'busy run: nothing')
            SP.LOOKED[0] = 0.0
            with mock.patch.object(audit, 'idle', return_value=True):
                check(SP.tick(r), 'idle run: queued', spares(repo))
                eq(SP.tick(r), '', 'looks again only after LOOK_EVERY')


def test_off_and_idle(tmp: Path):
    project(tmp, on=False)
    eq(CF.Config(S.ROOT).run['spare_limit'], False, 'off by default in a project that sets it false')
    eq(queue((use(), NOW)), '', 'off: nothing')
    eq(status.spare_line(), '', 'off: status says nothing')
    has(CFS.setting_problem('run', 'spare_limit', 'yes'), r'must be one of', 'off, on or now')
    eq(CFS.setting_problem('run', 'spare_limit', 'now'), '', 'now is a value')
    eq(SP.tick(SimpleNamespace(idle_said=False, branch='main')), '', 'not idle: no look')
    repo = Path(tempfile.mkdtemp(dir=tmp))
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n')
    eq(CF.Config(repo).run['spare_limit'], False, 'the default is off')


def test_spare_brief(tmp: Path):
    """F857: [run] spare_brief picks the (spare) brief; an unknown value is refused."""
    from agent_runner import spare_prompt as SPP
    repo = Path(tempfile.mkdtemp(dir=tmp))
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n')
    eq(CF.Config(repo).run['spare_brief'], 'proposal', 'unset: proposal')
    for v, want in ((None, 'one proposal'), ('proposal', 'one proposal'), ('deep', 'deep audit')):
        with mock.patch.object(S, 'C', SimpleNamespace(command='ar', run={} if v is None else {'spare_brief': v}), create=True):
            text = SPP.prompt('R1')
        has(text, want, f'{v}: its brief')
        check(('3 to 8' in text) == (v == 'deep'), f'{v}: files follow-ups only when deep')
    has(CFS.setting_problem('run', 'spare_brief', 'wide'), r'must be one of', 'unknown value refused')
    eq(CFS.setting_problem('run', 'spare_brief', 'deep'), '', 'deep is a value')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nspare_brief = "wide"\n')
    try:
        CF.Config(repo)
        check(False, 'config refuses an unknown spare_brief')
    except SystemExit as e:
        has(str(e), 'spare_brief', 'config refuses an unknown spare_brief')


def in_tmp(f):
    def go():
        with tempfile.TemporaryDirectory() as d:
            f(Path(d))
    go.__name__ = f.__name__
    return go


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_rules, test_pacing, test_room, test_queue, test_reset_mid_run, test_proposals, test_blocked_not_on_person, test_tick_idle,
                                                 test_off_and_idle, test_spare_brief)]))
