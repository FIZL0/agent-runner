#!/usr/bin/env python3
"""F427a: the until checks, read and run one at a time.

    python3 tests/test_until.py        (a temp repo, fake commands, a few seconds)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import __version__, config as CF, devices as D, plat, shared_tools as T, until as U, watch  # noqa: E402
from agent_runner import state as state_m
from agent_runner import config_settings as CFS


def line(code: str) -> str:
    return ' '.join(plat.quote(w.replace('\\', '/')) for w in (sys.executable, code))


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **T1** x | files: a.py | needs: phone\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    scripts = {'good': 'print("up")', 'quiet': '', 'later': 'import sys; print("still booting"); sys.exit(75)',
               'broken': 'import sys; print("out"); print("no route", file=sys.stderr); sys.exit(1)',
               'hang': 'import time; time.sleep(30)',
               'where': 'import os; print(os.path.basename(os.getcwd()), os.environ.get("AGENT_RUNNER_SLOT", "none"))'}
    toml = '[run]\ntest = "true"\nremote = false\n'
    for n, code in scripts.items():
        f = tmp / f'{n}.py'
        f.write_text(code, encoding='utf-8')
        toml += f'[run.checks.{n}]\ncmd = {json.dumps(line(str(f)))}\n'
    toml += 'label = "the folder"\n[run.tools.phone]\ncheck = "exit 0"\nlabel = "iPhone 15"\n'
    toml += '[models.providers.mine]\nkind = "openai"\nurl = "https://example.invalid/v1"\nkey_env = "MINE_KEY"\n'
    (repo / 'runner.toml').write_text(toml, encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def test_read():
    print('a check is one of four kinds, and names what is here')
    for bad in ('', 'true', 'rm -rf x', 'cmd:true', 'shell:true', 'Version:1.2.3', 'check:', 'check:true', 'check:good; true',
                'check:good,later', 'tool:tablet', 'tool:memory', 'login:nobody', 'version:1.2', 'version:v1.2.3',
                'version:1.2.3 && true', 'version:latest'):
        check(U.problem(bad), f'refused: {bad!r}')
        eq(U.run(bad)[0], U.CANNOT, f'and never run: {bad!r}')
    for good in ('version:0.66.0', 'login:claude', 'login:codex', 'login:mine', 'tool:phone', 'check:good', ' check:good '):
        eq(U.problem(good), '', f'taken: {good!r}')
    has(U.problem('check:nope'), 'good, quiet', 'it says which there are')
    has(U.problem('uptime'), r'run\.checks', 'a command is sent to runner.toml')
    eq([U.label(t) for t in ('version:0.66.0', 'login:codex', 'tool:phone', 'check:where', 'check:good')],
       ['version 0.66.0', 'codex login', 'iPhone 15', 'the folder', 'good'], 'what the screens call it')


def test_version():
    print('version: the run that is up, else this process')
    eq(U.run(f'version:{__version__}')[0], U.PASSED, 'equal passes')
    eq(U.run('version:999.0.0'), (U.NOT_YET, f'the run is on {__version__}'), 'newer does not')
    keep, plat.lock = plat.lock, lambda f: None  # a run is up
    try:
        st = state_m.C.notes('STATE')
        for have, want, got in (('0.9.0', '0.10.0', U.NOT_YET), ('0.10.0', '0.9.9', U.PASSED), ('1.0.0', '1.0.0', U.PASSED)):
            st.write_text(json.dumps({'version': have}), encoding='utf-8')
            eq(U.run(f'version:{want}'), (got, f'the run is on {have}'), f'{have} for {want}, compared as numbers')
        for text in ('{}', 'x', '[]'):
            st.write_text(text, encoding='utf-8')
            eq(U.run('version:0.1.0')[0], U.CANNOT, f'a STATE of {text} says no version')
    finally:
        plat.lock = keep


def test_login(tmp: Path):
    print('login: read from files on this machine')
    os.environ['PI_CODING_AGENT_DIR'] = str(tmp)
    auth = tmp / 'auth.json'
    for k in ('MINE_KEY', 'GEMINI_API_KEY'):
        os.environ.pop(k, None)
    eq(U.run('login:codex')[0], U.NOT_YET, 'none stored')
    past = (time.time() - 60) * 1000
    for cred, got in (({'type': 'oauth', 'refresh': 'r', 'expires': past}, U.PASSED), ({'type': 'oauth', 'expires': past}, U.NOT_YET),
                      ({'type': 'api_key', 'key': 'k'}, U.PASSED)):
        auth.write_text(json.dumps({'openai-codex': cred}), encoding='utf-8')
        state, words = U.run('login:codex')
        eq(state, got, f'codex: {sorted(cred)}')
        check('"k"' not in words, 'never the secret')
    eq(U.run('login:mine')[0], U.NOT_YET, 'a custom provider')
    os.environ['MINE_KEY'] = 'secret-key'
    state, words = U.run('login:mine')
    eq((state, 'secret-key' in words), (U.PASSED, False), 'with its key set')
    eq(U.run('login:ollama')[0], U.PASSED, 'a local one needs none')

    home = tmp / 'claude'
    home.mkdir()
    cred = home / '.credentials.json'
    os.environ['CLAUDE_CONFIG_DIR'] = str(home)
    keep, watch.own_claude_login = watch.own_claude_login, lambda agent='claude': True
    platform = sys.platform
    try:
        sys.platform = 'linux'
        eq(U.run('login:claude')[0], U.NOT_YET, 'no Claude login')
        sys.platform = 'darwin'
        cred.write_text('{}', encoding='utf-8')
        eq(U.run('login:claude')[0], U.CANNOT, 'nor from a file with no login')
        cred.unlink()
        eq(U.run('login:claude')[0], U.CANNOT, 'in the Keychain: not guessed')
        for days, got in ((30, U.PASSED), (1, U.PASSED), (-1, U.NOT_YET)):
            cred.write_text(json.dumps({'claudeAiOauth': {'refreshToken': 'r', 'refreshTokenExpiresAt':
                                                          (time.time() + days * 86400) * 1000}}), encoding='utf-8')
            eq(U.run('login:claude')[0], got, f'it ends in {days} days')
        watch.own_claude_login = lambda agent='claude': False
        for k in U.CLAUDE_KEYS:
            os.environ.pop(k, None)
        eq(U.run('login:claude')[0], U.CANNOT, 'another provider: not guessed')
        os.environ['ANTHROPIC_API_KEY'] = 'secret-key'
        eq(U.run('login:claude'), (U.PASSED, 'env ANTHROPIC_API_KEY'), 'a key')
        del os.environ['ANTHROPIC_API_KEY']
        keep_agent, state_m.C.run['agent'] = state_m.C.run['agent'], '/opt/wrapper'
        eq(U.run('login:claude')[0], U.CANNOT, "a wrapper's login cannot be read")
        state_m.C.run['agent'] = keep_agent
    finally:
        sys.platform, watch.own_claude_login = platform, keep


def test_tool():
    print('tool: free passes, busy and missing do not yet, unknown cannot run')
    eq(U.run('tool:phone'), (U.PASSED, 'free'), 'its own command, run')
    keep = T._state
    T._state = lambda: {'running': {'1': 'T1'}}
    eq(U.run('tool:phone'), (U.NOT_YET, 'held by T1'), 'a running task that needs it has it')
    T._state = keep
    D._write(D._folder() / 'devices.json', json.dumps({'devices': {'rig': {'kind': 'other', 'reach': 'git', 'description': '', 'exclusive': False}},
                                           'uses': {D.project(state_m.C): ['rig']}}).encode())
    eq(U.run('tool:rig'), (U.PASSED, 'free'), 'a device')
    eq(U.problem('tool:phone') + U.problem('tool:rig'), '', 'both are names it takes')
    keep = T.check
    try:
        for said, want in (((T.FREE, ''), (U.PASSED, 'free')), ((T.BUSY, 'F9'), (U.NOT_YET, 'held by F9')),
                           ((T.MISSING, 'unplugged'), (U.NOT_YET, 'unplugged')), ((T.UNKNOWN, 'its check failed'), (U.CANNOT, 'its check failed'))):
            T.check = lambda name, c=None, said=said: said
            eq(U.run('tool:phone'), want, said[0])
    finally:
        T.check = keep


def test_named():
    print('check: [run.checks.NAME], 0 passed, 75 not yet, else cannot run')
    os.environ['AGENT_RUNNER_SLOT'] = '1'
    try:
        eq(U.run('check:where'), (U.PASSED, 'proj none'), "in the main checkout, without a slot's markers")
    finally:
        os.environ.pop('AGENT_RUNNER_SLOT')
    eq(U.run('check:good'), (U.PASSED, 'up'), 'its first line')
    eq(U.run('check:quiet'), (U.PASSED, 'passed'), 'and words with none')
    eq(U.run('check:later'), (U.NOT_YET, 'still booting'), 'exit 75')
    eq(U.run('check:broken'), (U.CANNOT, 'its command failed (exit 1: no route)'), 'another exit')
    keep, U.CHECK_TIMEOUT = U.CHECK_TIMEOUT, 0.5
    t = time.monotonic()
    eq(U.run('check:hang'), (U.CANNOT, 'its command ran past 0.5 s'), 'a hang is cut off')
    check(time.monotonic() - t < 15, 'and not waited for')
    U.CHECK_TIMEOUT = keep
    eq(keep, 10.0, 'the limit is 10 s')


def test_config(repo: Path):
    print('config: a bad [run.checks] is named')
    for bad, why in (('x', 'table'), ({'a b': {'cmd': 'x'}}, 'a name is'), ({'x': {}}, 'needs cmd'), ({'x': 'true'}, 'needs cmd'),
                     ({'x': {'cmd': ' '}}, 'needs cmd'), ({'x': {'cmd': 'a', 'wat': 'b'}}, 'wat is not one of'),
                     ({'x': {'cmd': 'a', 'label': 3}}, 'label must be text')):
        has(CFS.checks_problem(bad), why, f'refused: {bad}')
        check(CFS.setting_problem('run', 'checks', bad), 'as a setting too')
    eq(CFS.setting_problem('run', 'checks', {'x': {'cmd': 'a', 'label': 'b'}}), '', 'cmd and label')
    f = repo / 'runner.toml'
    f.write_text('[run]\n[run.checks.vm]\nlabel = "VM"\n', encoding='utf-8')
    try:
        CF.Config(repo)
        check(False, 'a config with no cmd is refused')
    except SystemExit as e:
        has(str(e), r'\[run\.checks\.vm\] needs cmd', 'a config with no cmd is refused')


def test_date():
    import datetime
    from agent_runner import plan as P
    print('date: a block that waits for a day stays out of Needs you, and is freed once that day comes')
    for bad in ('date:2026-13-01', 'date:2026-12-3', 'date:tomorrow', 'date:2026-02-30'):
        check(U.problem(bad), f'refused: {bad!r}')
    eq(U.problem('date:2026-12-03'), '', 'a real day is taken')
    eq(U.label('date:2026-12-03'), '2026-12-03', 'what the screens call it')
    keep = U.today
    todo = state_m.C.todo
    text = todo.read_text(encoding='utf-8')
    try:
        U.today = lambda: datetime.date(2026, 12, 2)
        eq(U.run('date:2026-12-03'), (U.NOT_YET, 'today is 2026-12-02'), 'the day before: not yet')
        todo.write_text(text + '- [ ] **T2** later | files: b.py\n', encoding='utf-8')
        P.block('T2', 'measure a week on', todo=todo, until=['date:2026-12-03'])
        has(P.section(todo, 'T2')[0], r'BLOCKED: \(until date:2026-12-03\) measure a week on$', 'written as a date block')
        eq(P.asks(todo, all=True), [], 'not under Needs you')
        eq(P.until_waits(P.lines(todo)), {'T2': 'waits for 2026-12-03'}, 'it waits for the day')
        U.today = lambda: datetime.date(2026, 12, 3)
        eq(U.run('date:2026-12-03')[0], U.PASSED, 'on the day it passes')
        check(P.until_passed('T2', todo), 'and the task is freed')
        has(P.section(todo, 'T2')[0], r'^- \[ \] \*\*T2\*\*', 'open again')
    finally:
        U.today = keep
        todo.write_text(text, encoding='utf-8')


def test_host():
    print('host: a task blocked on an offline machine reopens by itself once ssh answers')
    for bad in ('host:', 'host:-oProxyCommand=x', 'host:a b', 'host:a;true'):
        check(U.problem(bad), f'refused: {bad!r}')
    for good in ('host:macbook', 'host:me@10.0.0.5', 'host:bench-1.local'):
        eq(U.problem(good), '', f'taken: {good!r}')
    eq(U.label('host:macbook'), 'macbook to answer', 'what the screens call it')
    keep = U.SSH
    try:
        U.SSH = [sys.executable, '-c', 'import sys; sys.exit(0)']
        eq(U.run('host:macbook'), (U.PASSED, 'macbook answers'), 'ssh answers: passed')
        U.SSH = [sys.executable, '-c', 'import sys; print("ssh: connect to host macbook port 22: Operation timed out", file=sys.stderr); sys.exit(255)']
        st, words = U.run('host:macbook')
        eq(st, U.NOT_YET, 'no answer: not yet')
        has(words, 'timed out', 'it says why')
        U.SSH = [str(Path(tempfile.gettempdir()) / 'no-such-ssh')]
        eq(U.run('host:macbook')[0], U.CANNOT, 'no ssh here: cannot run')
    finally:
        U.SSH = keep


def test_release(repo: Path):
    print('B1273 release: this project has released that version or a newer one (its git tags)')
    eq(U.problem('release:1.5.2'), '', 'taken')
    check(U.problem('release:v1.5'), 'a bad one is refused')
    eq(U.label('release:1.5.2'), 'release 1.5.2', 'what the screens call it')
    git(repo, 'tag', 'v1.5.1')
    git(repo, 'tag', 'notes')
    eq(U.run('release:1.5.2'), (U.NOT_YET, 'the newest release is 1.5.1'), 'v1.5.1: not yet')
    git(repo, 'tag', 'v1.5.2')
    eq(U.run('release:1.5.2')[0], U.PASSED, 'v1.5.2 passes')
    git(repo, 'tag', '-d', 'v1.5.2')
    git(repo, 'tag', '1.6.0')
    eq(U.run('release:1.5.2'), (U.PASSED, 'the newest release is 1.6.0'), '1.6.0 passes too')
    has(U.problem('version:999.0.0'), 'release:999.0.0', 'a version: wait above agent-runner points to release:')
    eq(U.problem(f'version:{__version__}'), '', 'one agent-runner has is taken')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    os.environ['AGENT_RUNNER_DEVICES'] = str(tmp / 'devices')
    repo = make_repo(tmp)
    state_m.init(repo)
    return report([test_read, test_version, lambda: test_login(tmp), test_tool, test_named, test_date, test_host, lambda: test_release(repo), lambda: test_config(repo)])


if __name__ == '__main__':
    sys.exit(main())
