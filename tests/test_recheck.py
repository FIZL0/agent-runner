#!/usr/bin/env python3
"""B1190: a BLOCKED or CONFIRM ask with a recheck the runner repeats by itself.

    python3 tests/test_recheck.py        (a temp repo, a second)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import plan as P, until as U, until_watch as W  # noqa: E402
from agent_runner import asks as A, state as state_m  # noqa: E402
from agent_runner import recheck as R  # noqa: E402

PLAN = '''# TODO

### Next

- [~] **T1** sign BLOCKED: BLOCKED: Re-sign WebDriverAgent on the phone; it expired
- [~] **T2** look BLOCKED: CONFIRM: Check the two dropdowns in a browser
- [~] **T3** pick BLOCKED: DECIDE: Which colour? [Red / Blue]
- [~] **T4** far BLOCKED: BLOCKED: Log in to the store again
'''


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text(PLAN, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nremote = false\n[run.checks.wda]\ncmd = "true"\n'
                                      '[run.checks.store]\ncmd = "true"\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


class Fake:
    def __init__(self):
        self.said, self.calls = {}, []

    def __call__(self, c):
        self.calls.append(c)
        return self.said.get(c, (U.NOT_YET, 'not yet'))


def listed(todo) -> set[str]:
    return {a[1] for a in P.asks(todo)}


def boxes(todo) -> dict[str, str]:
    return {t: b for _, b, t, _, _ in P.iter_tasks(P.lines(todo))}


def test_refusal(repo: Path):
    print('DECIDE takes no recheck; a check must be one until reads')
    has(R.refusal('DECIDE: Which colour? [Red / Blue]', ['check:wda']) or '', 'DECIDE', 'DECIDE refused, with why')
    eq(R.refusal('BLOCKED: re-sign it', ['check:wda']), '', 'BLOCKED takes one')
    eq(R.refusal('CONFIRM: look at it', ['check:wda', 'version:0.1.0']), '', 'CONFIRM takes several')
    has(R.refusal('BLOCKED: x', ['rm -rf /']) or '', 'no such check', 'a command is refused')
    has(R.refusal('BLOCKED: x', ['check:nope']) or '', 'nope', 'an unknown check is refused')
    has(R.refusal('waits for B12', ['check:wda']) or '', 'BLOCKED', 'only a person\'s ask takes one')


def test_round(repo: Path):
    print('listed while not yet; closes and reopens once it passes; cannot run adds no second card')
    todo = repo / 'plan/TODO.md'
    R.keep('T1', ['check:wda'])
    R.keep('T2', ['check:wda', 'version:0.0.1'])
    R.keep('T4', ['check:store'])
    A.ask_file('T1', state_m.C).write_text(json.dumps({'summary': 's', 'steps': ['a'], 'recheck': ['check:wda']}), encoding='utf-8')
    R.keep('T1', ['check:wda'])
    d = json.loads(A.ask_file('T1', state_m.C).read_text(encoding='utf-8'))
    eq(d.get('steps'), ['a'], 'keep leaves the steps')
    eq(R.of('T2'), ['check:wda', 'version:0.0.1'], 'kept with the ask')
    f = Fake()
    f.said['check:store'] = (U.CANNOT, 'no route')
    before = W.asks()
    eq(R.round_(todo, run=f), [], 'nothing passed')
    eq(listed(todo) >= {'T1', 'T2', 'T4'}, True, 'still under Needs you')
    eq(W.asks(), before, 'no until card for a recheck that cannot run')
    eq(sorted(set(f.calls)), ['check:store', 'check:wda', 'version:0.0.1'], 'each check runs')
    f.said['check:wda'] = (U.PASSED, 'signed')
    f.said['version:0.0.1'] = (U.PASSED, 'ok')
    eq(sorted(R.round_(todo, run=f)), ['T1', 'T2'], 'both reopen')
    b = boxes(todo)
    eq((b['T1'], b['T2'], b['T4']), (' ', ' ', '~'), 'open for their agents; T4 still waits')
    check('T1' not in listed(todo) and 'T2' not in listed(todo), 'cards closed')
    check('T4' in listed(todo), 'the one that cannot run keeps its one card')
    text = todo.read_text(encoding='utf-8')
    has(text, 'recheck passed', 'a note of what passed')
    check('**T2**' in text and '[x] **T2**' not in text, 'CONFIRM not ticked')
    check(not A.ask_file('T1', state_m.C).exists(), 'the ask file (and recheck) dropped')


def test_by_hand(repo: Path):
    print('answering by hand drops the recheck')
    R.keep('T4', ['check:store'])
    A.clear_ask('T4', repo / 'plan/TODO.md')
    eq(R.of('T4'), [], 'gone with the ask file')
    eq(R.round_(repo / 'plan/TODO.md', run=Fake()), [], 'nothing to run')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    repo = make_repo(tmp)
    state_m.init(repo)
    return report([lambda: test_refusal(repo), lambda: test_round(repo), lambda: test_by_hand(repo)])


if __name__ == '__main__':
    sys.exit(main())
