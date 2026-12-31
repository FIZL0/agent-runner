#!/usr/bin/env python3
"""F173: a setting saved for everyone is one key of runner.toml, committed alone on the shared branch and pushed.

    python3 tests/test_config.py        (temp repos with a bare remote, no agent; a few seconds)
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from _check import check, eq, git, report

from agent_runner import config as CF  # noqa: E402
from agent_runner import config_settings as CFS
from agent_runner import plan as P  # noqa: E402
from agent_runner import plansync  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import ui_model_actions as UA  # noqa: E402

TOML = '# ours\n[run]\ntest = "true"\nweekly_max = 90   # a cap\nslots = 2\n\n# the end\n[git]\nland_edited = "wait"\n'


def out(cwd: Path, *a: str) -> str:
    return git(cwd, *a).strip()


def project(tmp: Path, toml: bytes | None = TOML.encode(), extra: str = '') -> Path:
    repo, remote = tmp / 'proj', tmp / 'origin.git'
    (repo / 'plan').mkdir(parents=True)
    git(tmp, 'init', '-q', '--bare', str(remote))
    git(repo, 'init', '-q')
    git(repo, 'remote', 'add', 'origin', str(remote))
    (repo / '.gitignore').write_text('.runner/\nrunner.local.toml\n' + extra)
    (repo / 'plan' / 'TODO.md').write_text('# TODO\n\n### Next\n- [ ] **F1** It | files: a.py\n', encoding='utf-8')
    (repo / 'plan' / 'DONE.md').write_text('# DONE\n', encoding='utf-8')
    if toml is not None:
        (repo / 'runner.toml').write_bytes(toml)
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    git(repo, 'push', '-q', 'origin', 'main')
    S.init(repo)
    return repo


def save(key='weekly_max', value=80, table='run', **kw) -> dict:
    return U.setting_project(table, key, value, **kw)


def commits(repo: Path) -> int:
    return int(out(repo, 'rev-list', '--count', 'HEAD'))


def status(repo: Path) -> str:
    return git(repo, 'status', '--porcelain', '--untracked-files=all')


def test_one_key(tmp: Path) -> None:
    """Only that key changes, one commit of one file, pushed, no task; somebody else's edits stay out of it."""
    repo = project(tmp)
    todo = (repo / 'plan' / 'TODO.md').read_text(encoding='utf-8')
    (repo / 'mine.py').write_text('x\n')
    (repo / '.gitignore').write_text('.runner/\nrunner.local.toml\n# staged\n')
    git(repo, 'add', '.gitignore')
    with mock.patch.object(UA, 'RUN', [lambda argv: (1, f'ran {argv}')]):
        r = save()
    check(r['ok'] and 'not pushed' not in r['out'], 'saved and pushed', r)
    eq((repo / 'runner.toml').read_text(encoding='utf-8'), TOML.replace('= 90', '= 80'), 'that key only, its comment kept')
    eq(commits(repo), 2, 'one commit')
    eq(out(repo, 'show', '--name-only', '--format=%s', 'HEAD').split('\n'), ['settings: [run] weekly_max = 80', '', 'runner.toml'],
       'of one file')
    eq(out(tmp / 'origin.git', 'rev-parse', 'main'), out(repo, 'rev-parse', 'HEAD'), 'pushed')
    eq((repo / 'plan' / 'TODO.md').read_text(encoding='utf-8'), todo, 'no task')
    eq(status(repo), 'M  .gitignore\n?? mine.py', "the person's other edits are as they were")
    eq((save()['ok'], commits(repo)), (True, 2), 'the same value again: no commit')
    check(not save(key='nokey')['ok'] and not save(value=-1)['ok'], 'a bad one is refused')
    r = save(value=None, unset=True)
    check(r['ok'] and 'weekly_max' not in (repo / 'runner.toml').read_text(encoding='utf-8'), 'a reset takes it out', r)
    r = save(value='a | files: b')
    check(not r['ok'], 'still checked')
    check(save(key='prompt_extra', value='a | files: b — BLOCKED: x')['ok'], 'no task line: any text value is fine')


def test_line_ends(tmp: Path) -> None:
    """CRLF stays CRLF, with autocrlf too, and git sees nothing left to commit."""
    repo = project(tmp, TOML.replace('\n', '\r\n').encode())
    git(repo, 'config', 'core.autocrlf', 'true')
    git(repo, 'add', '--renormalize', '.')
    git(repo, 'commit', '-qm', 'crlf')
    check(save()['ok'], 'saved')
    eq((repo / 'runner.toml').read_bytes(), TOML.replace('= 90', '= 80').replace('\n', '\r\n').encode(), 'CRLF kept')
    eq(status(repo), '', 'nothing left dirty')


def test_waits_for_a_merge(tmp: Path) -> None:
    """A merge that is landing is waited for, and saves that come meanwhile are one commit."""
    repo = project(tmp)
    got: list = []
    S.LANDING.acquire()
    ts = [threading.Thread(target=lambda v=v: got.append(save(value=v))) for v in (81, 82, 83)]
    try:
        for t in ts:
            t.start()
            time.sleep(0.05)
        ts.append(threading.Thread(target=lambda: got.append(save(key='slots', value=4))))
        ts[-1].start()
        time.sleep(U.SETTING_SETTLE + 0.5)
        eq((got, commits(repo), (repo / 'runner.toml').read_text(encoding='utf-8')), ([], 1, TOML), 'nothing while it lands')
    finally:
        S.LANDING.release()
    for t in ts:
        t.join(30)
    eq([r['ok'] for r in got], [True] * 4, 'then all are saved')
    eq(commits(repo), 2, 'as one commit')
    eq((repo / 'runner.toml').read_text(encoding='utf-8'), TOML.replace('= 90', '= 83').replace('slots = 2', 'slots = 4'), 'the last of each')
    S.LANDING.acquire()
    try:
        with mock.patch.object(U, 'SETTING_WAIT', 0.1):
            r = save(value=70)
    finally:
        S.LANDING.release()
    check(not r['ok'] and 'landing' in r['out'], 'a landing that does not end: refused', r)
    eq((commits(repo), status(repo)), (2, ''), 'with nothing changed')
    S.MERGE.acquire()
    try:
        check(save(value=70)['ok'], 'a merge still in its gate does not hold it')
    finally:
        S.MERGE.release()


def test_refused(tmp: Path) -> None:
    """The person's own edits in runner.toml, another branch, a merge of their own, a failing commit: nothing changes."""
    repo = project(tmp)
    f = repo / 'runner.toml'
    for staged in (False, True):
        f.write_text(TOML + '# mine\n', encoding='utf-8')
        if staged:
            git(repo, 'add', 'runner.toml')
        r = save()
        check(not r['ok'] and 'uncommitted edits' in r['out'], 'refused', r)
        eq((f.read_text(encoding='utf-8'), commits(repo)), (TOML + '# mine\n', 1), 'and left alone')
    git(repo, 'reset', '-q', '--', 'runner.toml')
    git(repo, 'checkout', '-q', '--', 'runner.toml')
    git(repo, 'checkout', '-q', '-b', 'mine')
    r = save()
    check(not r['ok'] and 'mine out, not main' in r['out'], 'another branch is out', r)
    git(repo, 'checkout', '-q', 'main')
    (repo / '.git' / 'MERGE_HEAD').write_text(out(repo, 'rev-parse', 'HEAD') + '\n')
    r = save()
    check(not r['ok'] and 'under way' in r['out'], 'mid-merge', r)
    (repo / '.git' / 'MERGE_HEAD').unlink()
    hook = repo / '.git' / 'hooks' / 'pre-commit'
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\necho no >&2\nexit 1\n')
    hook.chmod(0o755)
    r = save()
    check(not r['ok'] and 'could not be committed' in r['out'], 'a commit that fails', r)
    hook.unlink()
    eq((f.read_text(encoding='utf-8'), commits(repo), status(repo)), (TOML, 1, ''), 'the file is as it was')
    f.write_text('run = { slots = 2 }\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'inline')
    r = save(key='slots', value=3)
    check(not r['ok'] and 'runner.toml' in r['out'] and 'local' not in r['out'], 'a key not on its own line names this file', r)
    eq(status(repo), '', 'and it is clean')


def test_push_fails(tmp: Path) -> None:
    repo = project(tmp)
    git(repo, 'remote', 'set-url', 'origin', str(tmp / 'gone.git'))
    r = save()
    check(r['ok'] and 'saved here, not pushed' in r['out'], 'said', r)
    eq((commits(repo), status(repo)), (2, ''), 'committed here')
    with mock.patch.object(P, '_push', side_effect=OSError('boom')):
        r = save(value=70)
    check(r['ok'] and 'not pushed' in r['out'] and 'boom' in r['out'], 'a push that breaks too', r)
    with mock.patch.dict('os.environ', AGENT_RUNNER_CONFIG=str(tmp / 'none.toml')), mock.patch.object(CFS, 'setting_check', lambda *a: ''):
        r = save(value=60)
    check(not r['ok'] and 'does not exist' in r['out'], 'a settings file that is gone', r)
    eq((U._SETTING_QUEUE, S.LANDING.locked()), ([], False), 'leaves nothing behind')


def test_device_over_it(tmp: Path) -> None:
    """A device override wins: the answer says so and the run is not told; without one it is told of `slots`."""
    repo = project(tmp)
    (repo / 'runner.local.toml').write_text('[run]\nslots = 5\n', encoding='utf-8')
    ran: list = []
    with mock.patch.object(UA, 'RUN', [lambda argv: (ran.append(argv), (0, ''))[1]]), mock.patch.object(S, 'run_up', lambda: True):
        r = save(key='slots', value=3)
        check(r['ok'] and 'This device keeps its own (5)' in r['out'], 'said', r)
        eq(ran, [], 'the run keeps its count')
        (repo / 'runner.local.toml').unlink()
        save(key='slots', value=4)
        eq(ran, [['slots', '4']], 'else it applies now')


def test_other_files(tmp: Path) -> None:
    """No runner.toml yet: made and committed. One git ignores, or outside the repo: written, no commit."""
    (tmp / 'a').mkdir()
    repo = project(tmp / 'a', None)
    check(save()['ok'], 'saved')
    eq(CF.tomllib.loads((repo / 'runner.toml').read_text(encoding='utf-8')), {'run': {'weekly_max': 80}}, 'made')
    eq((commits(repo), status(repo)), (2, ''), 'and committed')
    (tmp / 'b').mkdir()
    repo = project(tmp / 'b', extra='runner.toml\n')
    r = save()
    check(r['ok'] and 'not in git' in r['out'], 'ignored by git', r)
    eq((commits(repo), status(repo)), (1, ''), 'no commit')
    f = tmp / 'kit.toml'
    f.write_text('[agent-runner.run]\nslots = 1\n', encoding='utf-8')
    with mock.patch.dict('os.environ', AGENT_RUNNER_CONFIG=str(f)):
        r = save(key='slots', value=3)
    check(r['ok'] and 'slots = 3' in f.read_text(encoding='utf-8') and commits(repo) == 1, 'outside the repo', r)


def test_external_plan(tmp: Path) -> None:
    """With [plan] repo the save is a commit in the code repo, and the plan is not touched."""
    git(tmp, 'init', '-q', '--bare', str(tmp / 'plan.git'))
    toml = f'[plan]\nrepo = "{(tmp / "plan.git").as_posix()}"\ndir = "{(tmp / "clone").as_posix()}"\n\n' + TOML
    repo = project(tmp, toml.encode())
    plansync.ensure_clone(S.C)
    plan_head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=tmp / 'clone', capture_output=True, text=True).stdout
    check(S.C.plan_external and save()['ok'], 'saved')
    eq(commits(repo), 2, 'in the code repo')
    eq(subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=tmp / 'clone', capture_output=True, text=True).stdout, plan_head, 'not the plan')
    eq([t for _, _, t, _, _ in P.iter_tasks(P.lines(S.C.todo))] if S.C.todo.exists() else [], [], 'no task there')


def test_trusted_networks(tmp: Path) -> None:
    """F136: no trusted networks by default; a bad CIDR is an error that names it."""
    repo = project(tmp)
    eq(CF.Config(repo).raw['ui']['trusted_networks'], [], 'the default: the key is always needed')

    def said(value: str) -> str:
        (repo / 'runner.toml').write_text(f'[ui]\ntrusted_networks = {value}\n', encoding='utf-8')
        try:
            return str(CF.Config(repo).raw['ui']['trusted_networks'])
        except SystemExit as e:
            return str(e)
    eq(said('["tailnet", "192.168.1.0/24", "fd00::/8"]'), "['tailnet', '192.168.1.0/24', 'fd00::/8']", 'CIDRs and tailnet')
    for bad in ('100.64.0.0/99', '100.64.0.1/10', 'home'):
        got = said(f'["tailnet", "{bad}"]')
        check('[ui] trusted_networks' in got and repr(bad) in got, f'{bad} is an error that names it', got)
    for bad in ('"tailnet"', 'true', '[1]'):
        check('[ui] trusted_networks must be' in said(bad), f'{bad} is no list of networks', said(bad))
    from _trust import name_checks  # F481
    name_checks()
    import time
    from agent_runner import trust
    trust._names['omarchy-desktop.beetal-ling.ts.net'] = (time.monotonic(), ['100.101.1.2'])
    eq(CFS.setting_problem('ui', 'trusted_networks', ['omarchy-desktop.beetal-ling.ts.net', 'all']), '',
       'the Settings page saves a host name and all')
    trust._names.clear()


def test_releases_f193(tmp: Path) -> None:
    from agent_runner import setting_words as W
    repo = project(tmp)
    eq(CF.Config(repo).run['releases'], True, 'on by default')
    eq((CFS.setting_type('run', 'releases'), W.name('run', 'releases')), ('switch', 'Manage releases'), 'a switch')
    eq(W.order('run', 'releases') + 1, W.order('run', 'auto_release'), 'right above Release by itself')
    (repo / 'runner.toml').write_text('[run]\nreleases = "no"\n')
    try:
        CF.Config(repo)
        check(False, 'a word is refused')
    except SystemExit as e:
        check('[run] releases must be true or false' in str(e), 'a word is refused', e)
    (repo / 'runner.toml').write_text('[run]\nreleases = false\n')
    eq(CF.Config(repo).run['releases'], False, 'off')


def test_wrong_agent_b764b(tmp: Path) -> None:
    """B764b: a wrong [run] agent in a settings file loads, and the problem is said with its fix."""
    import os
    import subprocess as sp
    from agent_runner import cmds
    repo = project(tmp)
    wrapper = repo / 'my-claude'
    wrapper.write_text('#!/bin/sh\n', encoding='utf-8')
    wrapper.chmod(0o755)
    for v, said in (('pi', 'set it to "claude"'), ('/opt/bin/copilot', 'set it to "claude"'), ('nosuchagent', 'install it'),
                    ('', 'is empty'), (5, 'set it to "claude"'), ('./my-claude', ''), (str(wrapper), '')):
        (repo / 'runner.local.toml').write_text(f'[run]\nagent = {json.dumps(v)}\n', encoding='utf-8')
        c = CF.Config(repo)
        eq(c.run['agent'], v, f'agent = {v!r} loads')
        got = c.agent_problem
        check((said in got and got.startswith('[run] agent') and '\n' not in got) if said else got == '',
              f'and its problem is {said or "none"}', got)
    late = repo / 'late-agent'
    (repo / 'runner.local.toml').write_text('[run]\nagent = "late-agent"\n', encoding='utf-8')
    c = CF.Config(repo)
    check(c.agent_problem, 'a program that is not there')
    late.write_text('#!/bin/sh\n', encoding='utf-8')
    eq(c.agent_problem, '', 'until it is installed')

    local = repo / 'runner.local.toml'
    local.write_text("[run]\nagent = 'my-claude'\n", encoding='utf-8')
    S.init(repo)
    eq(U.snapshot(up=False, links={}, windows={})['agent_problem'], '', 'a right one: nothing')
    local.write_text("[run]\nagent = 'pi'\n", encoding='utf-8')
    line = U.snapshot(up=False, links={}, windows={})['agent_problem']
    check("'pi'" in line, 'a wrong one saved under a run that keeps its own is said too', line)
    local.write_text("[run]\nagent = 'nosuchagent'\n", encoding='utf-8')
    CF._cfg.cache_clear()
    S.init(repo)  # it died here
    snap = U.snapshot(up=False, links={}, windows={})
    check('install it' in snap['agent_problem'] and snap['agent_problem'] in snap['status'], 'the run page and the TUI say it', snap['status'])
    local.write_text("[run]\nagent = 'my-claude'\n", encoding='utf-8')
    eq(U.agent_problem(), '', 'fixed in the file: gone, in a process that has not loaded it too')
    local.write_text("[run]\nagent = 'nosuchagent'\n", encoding='utf-8')
    eq((U.agent_problem(st={'agent_problem': 'x'}), U.agent_problem(st={'agent_problem': ''})), ('x', ''), "an up run's own word wins")
    row = cmds.picker_rows([], repo, info=lambda r: {'up': False})[0]
    check(snap['agent_problem'] in cmds.picker_text([row], 0) and snap['agent_problem'] in cmds.launcher_text(row), 'the picker says it')
    r = sp.run([*CF.runner_cmd(), 'status'], cwd=repo, capture_output=True, text=True, encoding='utf-8',
               env={**os.environ, 'AGENT_RUNNER_REPO': str(repo)}, timeout=60)
    check(r.returncode == 0 and snap['agent_problem'] in r.stdout.splitlines(), 'status prints the line', r.stdout + r.stderr)
    local.write_text("[run]\nagent = 'my-claude'\n", encoding='utf-8')
    CF._cfg.cache_clear()
    S.init(repo)
    eq(U.agent_problem(), '', 'fixed: gone')


def test_global_provider_f443(tmp: Path) -> None:
    """F443: [models] provider takes every bare model name, opus/sonnet/haiku through [models.tiers]; a model that names
    its provider keeps it."""
    repo = project(tmp)
    c = CF.Config(repo)
    eq((c.model_provider, c.models['code'], c.models['kinds']['D']), ('claude', 'opus', 'sonnet'), 'claude by default: as before')
    (repo / 'runner.local.toml').write_text('[models]\nprovider = "copilot"\ncode = "claude:opus"\nfix = "codex:gpt-x"\n'
                                            'review = "gpt-6-sol"\nfallback = ["haiku"]\n[models.kinds]\nC = "opus"\n'
                                            '[models.tiers.copilot]\nhaiku = "mai-code-2-flash"\n', encoding='utf-8')
    c = CF.Config(repo)
    eq((c.models['kinds']['F'], c.models['kinds']['D'], c.models['kinds']['C']),
       ('copilot:claude-opus-5.5', 'copilot:claude-sonnet-5.5', 'copilot:claude-opus-5.5'), 'bare tiers: the provider’s own')
    eq((c.models['code'], c.models['fix']), ('opus', 'codex:gpt-x'), 'one that names its provider keeps it')
    eq(c.models['review'], 'copilot:gpt-6-sol', 'another bare name goes to the provider as it is')
    eq((c.models['docs'], c.fallback), ('copilot:mai-code-2-flash', ['copilot:mai-code-2-flash']), '[models.tiers] over the built-in')
    eq((c.task_model('F9', 'sonnet'), c.task_model('F9', 'claude:haiku'), c.task_model('X9')),
       ('copilot:claude-sonnet-5.5', 'haiku', 'opus'), "a task's own model: bare is the provider's")
    eq(c.task_model('D7'), 'copilot:claude-sonnet-5.5', "B864: a kind's default tier runs on [models] provider")
    (repo / 'runner.local.toml').write_text('', encoding='utf-8')
    live = CF.Config(repo)
    (repo / 'runner.local.toml').write_text('[models]\nprovider = "copilot"\n', encoding='utf-8')
    CF.reload(live, *[x for i, x in enumerate(CF.read_again(live)) if i != 1])
    eq(live.task_model('D7'), 'copilot:claude-sonnet-5.5', 'B864: also once the provider applies to a run that is up')
    (repo / 'runner.local.toml').write_text('', encoding='utf-8')
    eq(CF.settled(c)['models', 'provider'], 'copilot', 'a run that is up sees it change')
    for bad, said in (('provider = "acme"', '[models] provider must be one of'), ('provider = "ollama"', 'local provider'),
                      ('[models.tiers.copilot]\nbig = "x"', 'maps opus, sonnet or haiku'), ('[models.tiers.claude]\nopus = "x"', 'not a provider')):
        (repo / 'runner.local.toml').write_text(f'[models]\n{bad}\n', encoding='utf-8')
        try:
            CF.Config(repo)
            check(False, f'{bad!r} is refused')
        except SystemExit as e:
            check(said in str(e), f'{bad!r} is refused', e)
    (repo / 'runner.local.toml').write_text('', encoding='utf-8')
    eq(CFS.setting_check(repo, 'models', 'provider', 'gemini'), '', 'the page saves a provider')
    check('must be one of' in CFS.setting_check(repo, 'models', 'provider', 'nope'), 'not one it does not know')
    eq(CFS.setting_type('models', 'provider'), 'text', 'a pick of named providers, a custom one typed in the file')


def test_sizes_f470(tmp: Path) -> None:
    """F470: [models] sizes picks a task's model by its size: off by default, own model > size > kind > code, and a
    simple task that did not pass on its size's model retries once on its kind's."""
    from agent_runner import task_size
    repo = project(tmp)
    c = CF.Config(repo)
    eq((c.sizes, c.task_model('F9', '', 'simple')), ({}, 'opus'), 'off by default: the size is ignored')
    (repo / 'runner.local.toml').write_text('[models]\ncode = "haiku"\nsizes = { simple = "sonnet" }\n[models.kinds]\nX = "opus"\n',
                                            encoding='utf-8')
    c = CF.Config(repo)
    eq((c.task_model('F9', 'haiku', 'simple'), c.task_model('F9', '', 'simple'), c.task_model('F9', '', 'complex'),
        c.task_model('Q9', '', 'complex'), c.task_model('F9')),
       ('haiku', 'sonnet', 'opus', 'haiku', 'opus'), 'own model > size > kind > code; complex keeps its kind')
    eq(CFS.setting_check(repo, 'models', 'sizes', {'simple': 'haiku'}), '', 'the Settings page saves it')
    (repo / 'runner.local.toml').write_text('[models]\nsizes = { tiny = "sonnet" }\n', encoding='utf-8')
    try:
        CF.Config(repo)
        check(False, 'a size other than simple or complex is refused')
    except SystemExit as e:
        check('[models] sizes' in str(e), 'a size other than simple or complex is refused', e)
    (repo / 'runner.local.toml').write_text('[models]\nsizes = { simple = "sonnet" }\n', encoding='utf-8')
    c = CF.Config(repo)
    c.notes = lambda *p: tmp.joinpath('notes', *p)  # noqa: E731
    (tmp / 'notes').mkdir()
    todo = tmp / 'TODO.md'
    todo.write_text('# TODO\n\n### Next\n- [~] **D3** Reword | files: r.md | size: simple BLOCKED: x\n'
                    '- [ ] **D4** Other | files: s.md | size: simple | model: haiku\n', encoding='utf-8')
    ls = P.lines(todo)
    eq(task_size.retry_due(c, 'D3', ls, passed=True), False, 'passed: no retry')
    eq(task_size.retry_due(c, 'D4', ls, passed=False), False, 'its own model: no retry')
    eq(task_size.size_for(c, 'D3', 'simple'), 'simple', 'before a retry, the size picks the model')
    eq(task_size.retry_due(c, 'D3', ls, passed=False), False, 'its size model is its kind’s (D is sonnet): no retry')
    (repo / 'runner.local.toml').write_text('[models]\nsizes = { simple = "haiku" }\n', encoding='utf-8')
    c2 = CF.Config(repo)
    c2.notes = c.notes
    eq(task_size.retry_due(c2, 'D3', ls, passed=False), True, 'failed or blocked on its size’s model: retries')
    eq(task_size.size_for(c2, 'D3', 'simple'), '', 'the retry goes by its kind')
    eq(task_size.reopen_blocked(c2, 'D3', todo), True, 'its block is opened for the retry')
    check('- [ ] **D3**' in todo.read_text(), 'D3 open again', todo.read_text())
    eq(task_size.retry_due(c2, 'D3', P.lines(todo), passed=False), False, 'only once')
    eq(task_size.reopen_blocked(c2, 'D3', todo), False, 'and opened once')


def test_two_projects_f545(tmp: Path) -> None:
    """F545: two runners on one clone, each with its own branch: homes, notes and landings never cross."""
    import os
    from agent_runner import land as L
    repo = project(tmp)
    for p, b in (('a', 'alpha'), ('b', 'beta')):
        git(repo, 'branch', b)
        (repo / f'runner.{p}.toml').write_text(f'[run]\nproject = "{p}"\n[git]\nmaster_branch = "{b}"\n[plan]\nrepo = "../plan-{p}.git"\n')
    cs = {}
    for p in ('a', 'b'):
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_PROJECT': p, 'AGENT_RUNNER_HOME': str(tmp / 'runs')}):
            c = cs[p] = CF.Config(repo)
            eq(c.project, p, f'{p}: its project name')
            eq(c.home.name, p, f'{p}: its own home')
            eq(c.notes('x.log'), repo / '.runner' / p / 'x.log', f'{p}: its own notes')
    check(cs['a'].plan_repo.endswith('plan-a.git') and cs['b'].plan_repo.endswith('plan-b.git'), 'each its own plan repo')
    check(cs['a'].slots_dir != cs['b'].slots_dir, 'slot worktrees apart')
    eq(cs['a'].master_branch, 'alpha', 'a: its branch')
    eq(cs['b'].master_branch, 'beta', 'b: its branch')
    da, db = CF.land_dir(cs['a']), CF.land_dir(cs['b'])
    check(da != db and da != repo and db != repo, 'each lands in a worktree of its own', f'{da} {db}')
    eq(out(da, 'branch', '--show-current'), 'alpha', 'a lands on alpha')
    eq(out(db, 'branch', '--show-current'), 'beta', 'b lands on beta')
    eq(CF.land_dir(cs['a']), da, 'the same worktree next time')
    for p, b, f in (('a', 'alpha', 'fa.txt'), ('b', 'beta', 'fb.txt')):
        git(repo, 'checkout', '-q', '-b', f'task/{p}1', b)
        (repo / f).write_text(p)
        git(repo, 'add', f)
        git(repo, 'commit', '-qm', f'{p}1')
        merged = out(repo, 'rev-parse', 'HEAD')
        git(repo, 'checkout', '-q', 'main')
        with mock.patch.object(L, 'C', cs[p]):
            eq(L.land(f'{p.upper()}1', b, merged), None, f'{p} landed')
    check((da / 'fa.txt').exists() and not (da / 'fb.txt').exists(), 'a got only its own landing')
    check((db / 'fb.txt').exists() and not (db / 'fa.txt').exists(), 'b got only its own landing')
    check(not (repo / 'fa.txt').exists() and not (repo / 'fb.txt').exists(), 'the main checkout is untouched')
    eq(out(repo, 'branch', '--show-current'), 'main', 'the main checkout keeps its branch')


def test_device_file_f574(tmp: Path) -> None:
    """F574: the device file's [run] home is read for every repo; runner.local.toml and AGENT_RUNNER_HOME still win."""
    import os
    repo = project(tmp)
    dev = tmp / 'xdg' / 'agent-runner'
    dev.mkdir(parents=True)
    (dev / 'runner.toml').write_text(f'[run]\nhome = "{tmp}/devruns"\nslots = 7\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k != 'AGENT_RUNNER_HOME'}
    with mock.patch.dict(os.environ, {**env, 'XDG_CONFIG_HOME': str(tmp / 'xdg')}, clear=True):
        eq(CF.device_file(), dev / 'runner.toml', 'found under XDG_CONFIG_HOME')
        c = CF.Config(repo)
        eq(c.home, tmp / 'devruns', 'the device home')
        eq(c.run['slots'], 7, 'the device over runner.toml')
        (repo / 'runner.local.toml').write_text(f'[run]\nhome = "{tmp}/localruns"\n', encoding='utf-8')
        eq(CF.Config(repo).home, tmp / 'localruns', 'runner.local.toml wins')
        src = CF.setting_sources(repo)
        eq((src[('run', 'test')], src[('run', 'slots')], src[('run', 'home')]), ('repo', 'device', 'local'), 'sources')
        shown = CF.settings_in_force(repo)
        check('slots = 7  # device' in shown and 'test = "true"  # repo' in shown and '# local' in shown, 'run settings marks them', shown)
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME': str(tmp / 'envruns')}):
            eq(CF.Config(repo).home, tmp / 'envruns', 'the env wins over all')


def test_journal_default_f644(tmp: Path) -> None:
    """F644: journals are on by default (journal/), and journal = "" turns them off."""
    repo = project(tmp)
    eq(CF.Config(repo).journal, repo / 'journal', 'on by default')
    (repo / 'runner.local.toml').write_text('[plan]\njournal = ""\n', encoding='utf-8')
    eq(CF.Config(repo).journal, None, 'journal = "" turns it off')


def test_journal_in_external_plan_t97(tmp: Path) -> None:
    """T97: with an external plan a relative journal is the plan clone's and ~ is expanded; the brief prints it there."""
    repo = project(tmp)
    clone = tmp / 'clone'
    (repo / 'runner.local.toml').write_text(f'[plan]\nrepo = "{(tmp / "plan.git").as_posix()}"\ndir = "{clone.as_posix()}"\njournal = "journal"\n',
                                           encoding='utf-8')
    c = CF.Config(repo)
    eq(c.journal, clone / 'journal', 'relative to the plan clone')
    (repo / 'journal').mkdir()
    eq(CF.Config(repo).journal, repo / 'journal', 'a journal only the code repo has stays there')
    (repo / 'runner.local.toml').write_text(f'[plan]\nrepo = "{(tmp / "plan.git").as_posix()}"\ndir = "{clone.as_posix()}"\njournal = "~/j"\n',
                                           encoding='utf-8')
    eq(CF.Config(repo).journal, Path('~/j').expanduser(), '~ expanded')


def test_kept_git_answers_f653(tmp: Path) -> None:
    """F653: the top folder and main checkout are kept on disk, so a new run asks git nothing for them."""
    repo = project(tmp)
    kept = tmp / 'answers.json'
    with mock.patch.dict('os.environ', {'AGENT_RUNNER_GIT_ANSWERS': str(kept)}):
        CF.clear_git_cache()
        top, main = CF.toplevel(repo), CF.main_checkout(repo)
        check(kept.exists(), 'the answers are written down')
        CF.clear_git_cache()  # a new run
        with mock.patch.object(CF.subprocess, 'run', side_effect=AssertionError('git asked')):
            eq(CF.toplevel(repo), top, 'top folder read back')
            eq(CF.main_checkout(repo), main, 'main checkout read back')
        kept.write_text('not json', encoding='utf-8')
        CF.clear_git_cache()
        eq(CF.toplevel(repo), top, 'a broken file is asked again')
    with mock.patch.dict('os.environ', {'AGENT_RUNNER_GIT_ANSWERS': ''}):
        eq(CF.git_answers_file(), None, 'off when set empty')
    CF.clear_git_cache()


def test_modes_f665(tmp: Path) -> None:
    """F665: [run] mode is a preset over other keys, and a key set by hand wins."""
    repo = project(tmp)
    loc = repo / 'runner.local.toml'

    def mode(text: str) -> CF.Config:
        loc.write_text(text, encoding='utf-8')
        return CF.Config(repo)
    c = mode('[run]\ntest_since = "x {base}"\n')
    eq((c.run['mode'], c.run['review_min_lines'], c.run['test_since'], c.run['approve'], c.sizes),
       ('normal', 50, 'x {base}', False, {}), 'F754 normal is the default')
    c = mode('[run]\ntest = "make test"\n')
    eq((c.run['mode'], c.run['done_test'], c.run['test'], c.run['test_since'], c.run['review_min_lines'], c.sizes),
       ('normal', 'true', 'make test', '', 50, {}), 'F754 normal: done runs no tests, every merge runs the whole test')
    c = mode('[run]\nmode = "careful"\ntest = "make test"\naffected_tests = "t {files}"\n')
    eq((c.run['mode'], c.run['done_test'], c.run['affected_tests'], c.run['review_min_lines'], c.run['approve']),
       ('careful', '', 't {files}', 50, False), 'F754 careful set by hand stays careful: done runs the task\'s tests')
    c = mode('[run]\nmode = "rapid"\ntest_since = "x {base}"\n')
    eq((c.run['done_test'], c.run['test_since'], c.run['review_min_lines'], c.sizes),
       ('true', 'x {base}', 200, {'simple': 'sonnet'}), 'F754 rapid: as normal, a merge runs test_since')
    c = mode('[run]\nmode = "production"\naffected_tests = "t {files}"\ntest_since = ""\n')
    eq((c.run['done_test'], c.run['test_since'], c.run['review_min_lines'], c.run['approve']),
       ('', '', 0, True), 'F754 production: as careful, every change reviewed, test_since off, approve on')
    c = mode('[run]\nmode = "rapid"\n')
    eq((c.run['review_min_lines'], c.sizes, c.run['approve']), (200, {'simple': 'sonnet'}, False), 'rapid')
    c = mode('[run]\nmode = "production"\ntest_since = "x {base}"\n')
    eq((c.run['review_min_lines'], c.run['test_since'], c.run['approve']), (0, 'x {base}', True),
       'production; test_since set by hand wins')
    c = mode('[run]\nmode = "production"\n')
    eq(c.run['test_since'], '', 'production: test_since off')
    c = mode('[run]\nmode = "rapid"\nreview_min_lines = 10\n[models]\nsizes = { simple = "haiku" }\n')
    eq((c.run['review_min_lines'], c.sizes), (10, {'simple': 'haiku'}), 'keys set by hand win')
    c = mode('[run]\nmode = "production"\napprove = false\n')
    eq((c.run['approve'], c.run['review_min_lines']), (False, 0), 'production: approve set by hand wins')
    c = mode('[run]\nmode = "rapid"\n[models]\nsizes = { complex = "opus" }\n')
    eq(c.sizes, {'simple': 'sonnet', 'complex': 'opus'}, 'rapid fills in only the size not set')
    c = mode('[run]\nmode = "rapid"\ntest = "make test"\n')
    eq((c.run['done_test'], c.run['test']), ('true', 'make test'), 'F743 rapid: done runs no tests; the merge gate stays')
    eq(c.run['merge_test'], False, 'F905 rapid: merges run no tests')
    eq(mode('[run]\nmode = "rapid"\nmerge_test = true\n').run['merge_test'], True, 'F905: merge_test set by hand wins')
    eq(mode('[run]\nmode = "normal"\n').run['merge_test'], True, 'F905 normal: merges run tests')
    c = mode('[run]\nmode = "rapid"\ndone_test = "make quick"\n')
    eq(c.run['done_test'], 'make quick', 'F743 rapid: done_test set by hand wins')
    c = mode('[run]\nmode = "rapid"\naffected_tests = "t {files}"\n')
    eq((c.run['done_test'], c.run['affected_tests']), ('', 't {files}'), 'F743 rapid: affected_tests set by hand wins')
    c = mode('[run]\nmode = "careful"\n')
    eq(c.run['done_test'], '', 'F743 careful: done runs the gate')
    c = mode('[run]\nmode = "fast"\n')
    eq(c.run['mode'], 'normal', 'an unknown (or pre-0.32 old) mode is ignored')
    check(any('[run] mode' in w for w in c.warnings), 'and the run log says so', c.warnings)


def in_tmp(f):
    def go():
        print(f.__name__)
        with tempfile.TemporaryDirectory() as d:
            f(Path(d))
    return go


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_one_key, test_line_ends, test_waits_for_a_merge, test_refused, test_push_fails,
                                                 test_device_over_it, test_other_files, test_external_plan, test_trusted_networks,
                                                 test_releases_f193, test_wrong_agent_b764b, test_global_provider_f443, test_sizes_f470,
                                                 test_two_projects_f545, test_device_file_f574, test_journal_default_f644, test_journal_in_external_plan_t97,
                                                 test_kept_git_answers_f653, test_modes_f665)]))
