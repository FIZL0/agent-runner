#!/usr/bin/env python3
"""F640: watchers: three modes, the loop's tick, `run watch`, and their list in the Goals tab."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402
from _web import in_tmp  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import until  # noqa: E402
from agent_runner import watcher as WA  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_goal as WG  # noqa: E402


def _tick(d, now, result, queued, told, open_=()):
    return WA.tick(d, now=now, until_run=lambda c: (result, 'said'), queue=lambda k, t: queued.append((k, t)) or f'F{len(queued)}',
                   notify=told.append, open_ids=lambda: set(open_), log=lambda s: None)


def test_check_only(tmp: Path) -> None:
    w = WA.add(tmp, 'Tell me when the reply comes', mode='check', check='date:2020-01-01')
    eq(w['id'], 'W1', 'first watcher')
    q, told = [], []
    _tick(tmp, 1000, until.NOT_YET, q, told)
    eq((q, told), ([], []), 'not yet: nothing done')
    _tick(tmp, 1100, until.PASSED, q, told)
    eq(told, [], 'not due again before its minutes')
    _tick(tmp, 1000 + 601, until.PASSED, q, told)
    check(told and 'W1' in told[0] and not q, 'check only notifies, queues nothing')
    eq(WA.load(tmp)[0]['state'], WA.DONE, 'done once fired')
    eq(WA.listed(tmp), [], 'a done watcher is not listed')


def test_agent_cap(tmp: Path) -> None:
    WA.add(tmp, 'Fix CI', mode='agent', check='date:2020-01-01', keep=True, cap=1)
    q, told = [], []
    _tick(tmp, 1000, until.PASSED, q, told)
    check(len(q) == 1 and q[0][0] == 'R' and 'W1' in q[0][1], 'an agent session is a queued task')
    _tick(tmp, 2000, until.PASSED, q, told, open_={'F1'})
    eq(len(q), 1, 'one session at a time')
    _tick(tmp, 3000, until.PASSED, q, told)
    w = WA.load(tmp)[0]
    eq((len(q), w['state'], w['why']), (1, WA.PAUSED, WA.CAP_REACHED), 'the cap pauses it')
    _tick(tmp, 3000 + 2 * 86400, until.PASSED, q, told)
    eq((len(q), WA.load(tmp)[0]['state']), (2, WA.OPEN), 'a new day resumes it')


def test_timer_and_url(tmp: Path) -> None:
    WA.add(tmp, 'Read the log', mode='timer', cap=2)
    q, told = [], []
    _tick(tmp, 1000, until.NOT_YET, q, told)
    eq(len(q), 1, 'a timer acts on every tick, no check')
    check(WA.problem('check', '', 'notify', 10, 3) != '', 'check only needs a check')
    check(WA.problem('timer', '', 'notify', 10, 0) != '', 'agent on timer needs a cap')
    w = {'check': 'url:http://x'}
    r, _, keep = WA.run_check(w, url_read=lambda u: 'a')
    eq(r, until.NOT_YET, 'the first read is kept')
    eq(WA.run_check({**w, **keep}, url_read=lambda u: 'b')[0], until.PASSED, 'a change fires')


def test_timer_nothing_new(tmp: Path) -> None:
    """F795: a timer watcher with a check looks first and files a task only when there is something new."""
    WA.add(tmp, 'Read the page', mode='timer', check='url:http://x', cap=5)
    q, page = [], ['a']
    def go(now):
        WA.tick(tmp, now=now, url_read=lambda u: page[0], queue=lambda k, t: q.append(t) or 'R1', notify=None,
                open_ids=lambda: set(), log=lambda s: None)
    go(1000)
    go(2000)
    eq(q, [], 'nothing new: no task queued')
    page[0] = 'b'
    go(3000)
    eq(len(q), 1, 'something new: one task')
    go(4000)
    eq(len(q), 1, 'then nothing new again: no task')
    eq(WA.load(tmp)[0]['state'], WA.OPEN, 'a timer stays open')


def test_ci_and_step(tmp: Path) -> None:
    """F641: ci:BRANCH fires when the latest run's result changes; then step:NAME runs the named check's command."""
    w = {'check': 'ci:main'}
    r, words, keep = WA.run_check(w, ci_read=lambda b: 'success')
    eq((r, keep), (until.NOT_YET, {'seen': 'success'}), 'the first CI result is kept')
    eq(WA.run_check({**w, **keep}, ci_read=lambda b: 'success')[0], until.NOT_YET, 'same result: not yet')
    r, words, _ = WA.run_check({**w, **keep}, ci_read=lambda b: 'failure')
    check(r == until.PASSED and 'went red' in words, 'CI went red fires')
    eq(WA.run_check(w, ci_read=lambda b: (_ for _ in ()).throw(OSError('no gh')))[0], until.CANNOT, 'no gh: cannot')
    check(WA.problem('check', 'ci:', 'notify', 10, 3) != '', 'ci: needs a branch')
    WA.add(tmp, 'Deploy when green', mode='check', check='date:2020-01-01', then='step:deploy', keep=True, every=5)
    ran, told = [], []
    WA.tick(tmp, now=1000, until_run=lambda c: (until.PASSED, 'ok'), queue=None, notify=told.append,
            log=lambda s: None, step_run=lambda c: ran.append(c) or (until.PASSED, ''))
    eq(ran, ['check:deploy'], 'the step ran its check')
    check(told and 'step deploy done' in told[0], 'its result is told')
    w = WA.load(tmp)[0]
    eq((w['state'], w['every']), (WA.OPEN, 5), 'keep and every are kept')


def test_loop_tick_commits(tmp: Path) -> None:
    """B1033: a task the watcher files is committed through the plan, not left as an edit in the main checkout."""
    import subprocess
    g = lambda *a: subprocess.run(['git', *a], cwd=tmp, capture_output=True, text=True)
    g('init', '-q')
    g('config', 'user.email', 't@t')
    g('config', 'user.name', 't')
    (tmp / 'plan').mkdir()
    todo, done = tmp / 'plan' / 'TODO.md', tmp / 'plan' / 'DONE.md'
    todo.write_text('# TODO\n\n- [ ] **F1** first\n', encoding='utf-8')
    done.write_text('# Done\n', encoding='utf-8')
    notes = tmp / '.runner'
    notes.mkdir()
    (tmp / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    g('add', '-A')
    g('commit', '-qm', 'init')
    WA.add(notes, 'Look into it', mode='timer', check='', cap=3)
    c = SimpleNamespace(todo=todo, done=done, root=tmp, plan_external=False, plan_dir=tmp / 'plan',
                        notes=lambda *p: notes.joinpath(*p))
    WA.loop_tick(c, log=lambda s: None)
    eq(g('status', '--porcelain').stdout, '', 'the main checkout is clean after the watcher files a task')
    check('W1' in g('show', 'HEAD:plan/TODO.md').stdout, 'the new task is committed')


def test_web(tmp: Path) -> None:
    for a in ('watcher_list', 'watcher_new', 'watcher_pause', 'watcher_resume', 'watcher_delete'):
        check(a in U.ACTIONS and a not in W.WEB_REFUSED, f'{a} is an action the web takes')
    old = S.C
    S.C = SimpleNamespace(notes=lambda *p: tmp.joinpath(*p), done=tmp / 'DONE.md', todo=tmp / 'TODO.md')
    try:
        check(not WG.watcher_new('x', check='', mode='check')['ok'], 'refused with no check')
        check(WG.watcher_new('Tell me', check='url:https://example.com', mode='check', every='5', cap='', keep=True)['ok'], 'added')
        eq((WA.load(tmp)[0]['every'], WA.load(tmp)[0]['keep']), (5.0, True), 'the form sets every and keep')
        w = WG.watcher_list()['watchers'][0]
        check('watcher W1' in w['lead'] and 'watchers.json' in w['lead'], 'the chat lead names it and its file')
        WG.watcher_pause('W1')
        eq(WG.watcher_list()['watchers'][0]['state'], 'paused', 'paused')
        WG.watcher_resume('W1')
        check(WG.watcher_delete('W1')['ok'] and not WG.watcher_list()['watchers'], 'deleted')
    finally:
        S.C = old
    page = W.PAGE.read_text(encoding='utf-8')
    check('watchersHTML()' in page and 'data-watch="chat"' in page, 'the Goals tab lists watchers with Chat')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_check_only, test_agent_cap, test_timer_and_url, test_timer_nothing_new, test_ci_and_step, test_loop_tick_commits, test_web)]))
