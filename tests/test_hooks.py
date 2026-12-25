#!/usr/bin/env python3
"""F847: project hooks: [hooks] idle and merge, when each runs, what it is told, what it pushes, and how it fails.

    python3 tests/test_hooks.py        (no network; a few seconds of git)
"""
from __future__ import annotations

import json
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import check, eq, git, has, report

from agent_runner import config as CF, freeze, hooks as H, loop, loop_after, main_clean, state as S, web_push  # noqa: E402

PUSHED: list[str] = []
SEES = ('{ echo "prev=$AGENT_RUNNER_PREV"; echo "head=$AGENT_RUNNER_HEAD"; echo "home=$AGENT_RUNNER_HOME"; '
        'echo "at=$(git rev-parse HEAD)"; echo "$AGENT_RUNNER_LANDED" | sed "s/^/title=/"; echo end; } >> .runner/ran')


def project(tmp: Path, hooks: str, run: str = '') -> Path:
    repo = Path(tempfile.mkdtemp(dir=tmp)).resolve()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n\n- [x] **F9** Title from the plan. More.\n', encoding='utf-8')
    (repo / 'runner.toml').write_text(f'[run]\ntest = "true"\nremote = false\n{run}\n[hooks]\n{hooks}\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    S.init(repo)
    PUSHED.clear()
    H.WAITS.clear()
    return repo


def land(repo: Path, tid: str, title: str = '', kind: str = S.EV_LANDED) -> str:
    """A task lands: its commit is on the shared branch, and the run logs it."""
    (repo / f'{tid}.txt').write_text(tid, encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', f'{tid}: work')
    S.log(f'{tid}: merged, ticked', kind, tid, **({'title': title} if title else {}))
    return git(repo, 'rev-parse', 'HEAD')


def run(idle: bool = True, **over):
    d = dict(idle_said=idle, once=False, procs={}, waiting={}, merging=[], running={}, tried=set(), branch='main', restart_due=False)
    return SimpleNamespace(**{**d, **over})


def tick(idle: bool = True, **over) -> str:
    """One tick, and the hook it started waited for."""
    got = H.tick(run(idle, **over))
    for t in list(H.GOING):
        t.join(30)
    check(not H.busy() and not S.LANDING.locked() and not main_clean.BUSY.locked(), 'nothing is held after it')
    return got


def ran(repo: Path) -> list[list[str]]:
    f = repo / '.runner/ran'
    return [x.strip().splitlines() for x in f.read_text(encoding='utf-8').split('end\n') if x.strip()] if f.exists() else []


def said(repo: Path) -> str:
    return (repo / '.runner/run.log').read_text(encoding='utf-8')


def test_idle(tmp: Path) -> None:
    print('idle: with new merges it runs once and notifies; with none it does nothing')
    repo = project(tmp, f"idle = '''{SEES}; echo building; echo 'notify: App 1.2 is ready' '''")
    old = land(repo, 'F1', 'Landed before it was set')
    eq((tick(), ran(repo)), ('', []), 'set just now: it goes by what lands from here on')
    eq((tick(), ran(repo)), ('', []), 'idle with nothing landed: nothing')
    land(repo, 'F2', 'Second thing')
    git(repo, 'commit', '-q', '--allow-empty', '-m', 'plan: add B7')
    head = land(repo, 'F9')
    eq((tick(idle=False), ran(repo)), ('', []), 'not while the run is busy')
    eq(tick(merging=[threading.current_thread()]), '', 'nor while one merges')
    eq(tick(), 'idle', 'idle with new merges: it runs')
    eq(ran(repo), [[f'prev={old}', f'head={head}', f'home={S.C.home}', f'at={head}', 'title=Second thing',
                    'title=Title from the plan']], 'at the main checkout, told what landed')
    eq(PUSHED, ['App 1.2 is ready'], 'its last line is pushed')
    has(said(repo), 'building', 'its output is in the run log')
    has((repo / '.runner/hook-idle.log').read_text(encoding='utf-8'), 'building\nnotify: App', 'and in a file of its own')
    eq((tick(), len(ran(repo)), len(PUSHED)), ('', 1, 1), 'once')
    git(repo, 'commit', '-q', '--allow-empty', '-m', 'plan: add B8')
    eq((tick(), len(ran(repo))), ('', 1), 'a plan commit is no merge')
    S.init(repo)
    eq((tick(), len(ran(repo))), ('', 1), 'nor again after a restart')
    S.log('F2: merged, ticked', S.EV_LANDED, 'F2')
    eq(tick(), 'idle', 'the commit is another one since (the plan commit)')
    S.log('F2: merged, ticked', S.EV_LANDED, 'F2', title='Title from the log')
    eq((tick(), len(ran(repo))), ('', 2), 'never twice at one commit')
    land(repo, 'F3', 'Third')
    eq((tick(), ran(repo)[2][4:]), ('idle', ['title=Title from the log', 'title=Third']), 'and what it was not told then comes with the next')


def test_failure(tmp: Path) -> None:
    print('a failure is one log line and one push, and the run goes on')
    repo = project(tmp, "idle = 'echo no signing key; exit 3'")
    tick()
    land(repo, 'F1', 'One')
    eq(tick(), 'idle', 'it runs')
    fails = [l for l in said(repo).splitlines() if 'failed' in l]
    eq(len(fails), 1, 'one line')
    has(fails[0], 'exit 3: no signing key; the run goes on', 'with why')
    eq(PUSHED, ['The idle hook failed: exit 3: no signing key'], 'one push')
    eq((tick(), len(PUSHED)), ('', 1), 'not tried again at that commit')
    land(repo, 'F2', 'Two')
    eq(tick(), 'idle', 'but after the next landing')

    repo = project(tmp, "idle = 'exec sleep 20'", 'hooks_timeout = 1')
    tick()
    land(repo, 'F1', 'One')
    tick()
    has(PUSHED[0], r'ran past \[run\] hooks_timeout \(1s\)', 'one past its time is stopped')

    repo = project(tmp, "idle = 'echo \"notify: hi\"; exit 1'")
    tick()
    land(repo, 'F1', 'One')
    with mock.patch.object(web_push, 'notify', side_effect=OSError('no net')):
        eq(tick(), 'idle', 'a push that fails stops nothing')
    has(said(repo), r'could not push \(no net\)', 'and is logged')
    with mock.patch.object(H, 'noted', side_effect=RuntimeError('boom')):
        eq(tick(), '', 'nor does a fault of its own')


def test_merge(tmp: Path) -> None:
    print('the merge hook runs per landing, busy or not')
    repo = project(tmp, f"merge = '''{SEES}'''")
    tick(idle=False)
    a = land(repo, 'F1', 'One')
    eq(tick(idle=False), 'merge', 'after the first')
    b = land(repo, 'F2', 'Two')
    with mock.patch.object(S, 'stopping', lambda: True):
        eq(tick(idle=False), 'merge', 'after the second, also while the run stops')
    eq([(r[0], r[1], r[4:]) for r in ran(repo)[1:]], [(f'prev={a}', f'head={b}', ['title=Two'])], 'each told its own')
    land(repo, 'F3', 'Three')
    land(repo, 'F4', 'Four', S.EV_PART)
    eq((tick(idle=False), ran(repo)[2][4:]), ('merge', ['title=Three', 'title=Four']), 'two at once: one run with both')
    eq((tick(idle=False), len(ran(repo)), PUSHED), ('', 3, []), 'and no more; it asked for no push')


def test_waits(tmp: Path) -> None:
    print('never during a merge, nor over edits; a merge waits for it')
    repo = project(tmp, f"merge = '''{SEES}; while [ ! -e .runner/go ]; do sleep 0.05; done'''\nidle = '''{SEES}'''")
    tick()
    land(repo, 'F1', 'One')
    with S.LANDING:
        eq(H.tick(run()), '', 'a merge is landing: later')
    with main_clean.BUSY:
        eq(H.tick(run()), '', 'the daily clean-up runs: later')
    (repo / 'runner.toml').write_text((repo / 'runner.toml').read_text() + '# mine\n', encoding='utf-8')
    eq((tick(), tick(), said(repo).count('uncommitted edits')), ('', '', 1), 'edits in the checkout: later, said once')
    git(repo, 'checkout', '-q', '--', 'runner.toml')
    git(repo, 'checkout', '-qb', 'other')
    eq(tick(), '', 'another branch out: later')
    git(repo, 'checkout', '-q', 'main')
    (repo / 'new.txt').write_text('built', encoding='utf-8')
    eq(tick(restart_due=True), '', 'a restart is due: after it')
    eq(H.tick(run()), 'merge', 'then it runs, a new file or not')
    check(H.busy() and S.LANDING.locked(), 'nothing lands under it')
    eq(H.tick(run()), '', 'and the idle one waits its turn')
    (repo / '.runner/go').touch()
    for t in list(H.GOING):
        t.join(30)
    eq((tick(), tick(), len(ran(repo))), ('idle', '', 2), 'which comes next')


def test_stop_now(tmp: Path) -> None:
    print('a stop now ends it: nothing pushed, and no merge starts to land')
    repo = project(tmp, "idle = 'exit 1'")
    tick()
    land(repo, 'F1', 'One')
    freeze.STOPPER.append(threading.get_ident())
    try:
        H.tick(run())
        for t in list(H.GOING):
            t.join(30)
        eq((PUSHED, S.LANDING.locked(), 'failed' in said(repo)), ([], True, False), 'quiet, and still held')
    finally:
        freeze.STOPPER.clear()
        H._free()


def test_settings(tmp: Path) -> None:
    print('settings: off by default, checked, and in the loop')
    repo = project(tmp, '')
    eq((CF.DEFAULTS['hooks'], S.C.run['hooks_timeout']), ({'idle': '', 'merge': ''}, 1800), 'defaults')
    land(repo, 'F1', 'One')
    eq((tick(), (repo / '.runner/hooks.json').exists()), ('', False), 'none set: nothing is even noted')
    for bad in ('[hooks]\nidle = 5\n', '[run]\nhooks_timeout = -1\n'):
        (repo / 'runner.toml').write_text(bad, encoding='utf-8')
        try:
            CF.Config(repo)
            check(False, f'{bad!r} is refused')
        except SystemExit as e:
            has(str(e), 'hooks', 'refused, and says which')
    repo = project(tmp, "merge = 'true'")
    tick()
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n', encoding='utf-8')
    CF._cfg.cache_clear()
    S.init(repo)
    tick()
    eq(json.loads((repo / '.runner/hooks.json').read_text()), {}, 'one turned off starts afresh when it is set again')
    check(loop_after.hooks is H and loop.hooks is H, 'the loop runs it, and waits for one before it stops or powers off')


def main() -> int:
    def notify(line, paths, *a, **kw):
        PUSHED.append(line)
        return 1, 'Sent to 1 device.'
    with tempfile.TemporaryDirectory() as t, mock.patch.object(web_push, 'notify', notify):
        tmp = Path(t)
        return report([lambda f=f: f(tmp) for f in (test_idle, test_failure, test_merge, test_waits, test_stop_now, test_settings)])


if __name__ == '__main__':
    raise SystemExit(main())
