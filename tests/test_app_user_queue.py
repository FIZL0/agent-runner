"""F824a: the idle run queues an app-use pass once [app_user] every = N changes have landed since the last one."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, git, has, report  # noqa: E402
from agent_runner import app_user, app_user_queue as Q, plan as P, state as S, status  # noqa: E402

AT = [0]
BLOCK = '[app_user]\nstart = "./app"\nshot = "./shot"\nstop = "./stop"\nevery = 3\n'


def project(tmp: Path, block: str = BLOCK) -> Path:
    repo = Path(tempfile.mkdtemp(dir=tmp))
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n' + block, encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    (repo / 'app.py').write_text('x = 1\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    S.init(repo)
    AT[0] = 0
    return repo


def land(*ids):
    AT[0] += 1
    when = (dt.datetime.now() + dt.timedelta(minutes=AT[0])).isoformat(timespec='seconds')
    with open(S.C.notes('events.jsonl'), 'a', encoding='utf-8') as f:
        for t in ids:
            f.write(json.dumps({'time': when, 'kind': S.EV_LANDED, 'id': t, 'text': f'{t}: merged'}) + '\n')


def run():
    return SimpleNamespace(idle_said=True, once=False, procs={}, waiting={}, merging=[], running={}, tried=set(),
                           branch='main', restart_due=False, held_merges=[])


def tick() -> str:
    Q.LOOKED[0] = 0.0
    return Q.tick(run())


def test_landed(tmp: Path):
    print('N landed and idle: one app-use pass naming the changed files, once')
    repo = project(tmp)
    eq(tick(), '', 'none landed: no pass')
    land('F1', 'F2')
    eq(tick(), '', 'two landed: not yet')
    land('F3')
    tid = tick()
    check(bool(tid), 'the third queues one', tid)
    l = next(x for x in P.lines(repo / 'plan/TODO.md') if f'**{tid}**' in x)
    check(app_user.tagged(l), 'tagged (app use)', l)
    has(l, r'app\.py', 'names the changed files')
    has(l, r'one everyday task', 'plus an everyday task')
    eq(git(repo, 'log', '-1', '--format=%s'), f'Plan: {tid}, app use (3 landed)', 'committed')
    ev = json.loads(S.C.notes('events.jsonl').read_text().splitlines()[-1])
    eq(ev['kind'], S.EV_APP_USE, 'an event')
    check(ev['kind'] in status.LATELY, 'status lists it')
    eq(status.since_event(ev, {})[2], f'queued {tid} (app use: 3 landed)', 'and says it')
    eq(tick(), '', 'nothing landed since: no second pass')
    land('F4', 'F5', 'F6')
    eq(tick(), '', 'none while one is open')


def test_zero_and_off(tmp: Path):
    print('0 landed, or no [app_user] block: no pass')
    project(tmp)
    eq((tick(), Q.queue('main')), ('', ''), '0 landed')
    project(tmp, block='')
    land('F1', 'F2', 'F3', 'F4')
    eq((tick(), Q.queue('main')), ('', ''), 'no block')


def in_tmp(f):
    def go():
        with tempfile.TemporaryDirectory() as d:
            f(Path(d))
    go.__name__ = f.__name__
    return go


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(f) for f in (test_landed, test_zero_and_off)]))
