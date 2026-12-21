#!/usr/bin/env python3
"""B1190b: the run repeats an ask's recheck in until_watch's rounds and reopens the task, committed.

    python3 tests/test_recheck_land.py        (a temp repo, a second)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import plan as P, until as U, until_watch as W  # noqa: E402
from agent_runner import asks as A, land, state as S  # noqa: E402

PLAN = '''# TODO

### Next

- [~] **T1** sign BLOCKED: BLOCKED: Re-sign WebDriverAgent on the phone; it expired
- [~] **T2** look BLOCKED: CONFIRM: Check the two dropdowns in a browser
'''


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text(PLAN, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nremote = false\n[run.checks.wda]\ncmd = "true"\n'
                                      '[run.checks.web]\ncmd = "true"\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def boxes(repo: Path) -> dict[str, str]:
    return {t: b for _, b, t, _, _ in P.iter_tasks(P.lines(repo / 'plan/TODO.md'))}


def test_round(repo: Path):
    print('a passing recheck reopens the task with its note, committed, and its Needs you card is gone')
    todo = repo / 'plan/TODO.md'
    for t, c in (('T1', 'check:wda'), ('T2', 'check:web')):
        p = A.ask_file(t, S.C)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({'summary': 's', 'recheck': [c]}), encoding='utf-8')
    said = {'check:wda': (U.PASSED, 'signed'), 'check:web': (U.NOT_YET, 'not yet')}
    run = lambda c: said[c]  # noqa: E731
    S.MERGE.acquire()
    try:
        eq(W.recheck_round('main', run=run), [], 'a merge holds the turn')
    finally:
        S.MERGE.release()
    eq(boxes(repo)['T1'], '~', 'still blocked, tried next round')
    eq(W.recheck_round('main', run=run), ['T1'], 'T1 reopened; T2 still waits')
    eq(boxes(repo), {'T1': ' ', 'T2': '~'}, 'open in the plan')
    has(todo.read_text(encoding='utf-8'), 'recheck passed', 'the note says what passed')
    has(git(repo, 'log', '-1', '--format=%s').strip(), 'reopen T1', 'committed')
    eq(git(repo, 'status', '--porcelain', '--', 'plan/TODO.md').strip(), '', 'nothing left uncommitted')
    eq({a[1] for a in P.asks(todo)}, {'T2'}, 'the Needs you card gone')
    check(not A.ask_file('T1', S.C).exists(), 'the ask file (and recheck) dropped')
    eq(W.recheck_round('main', run=run), [], 'nothing more passes')
    eq(land.reopen_recheck('main', [('T1', 'again')]), [], 'a task no longer asked is not reopened again')


def main() -> int:
    repo = make_repo(Path(tempfile.mkdtemp()))
    S.init(repo)
    return report([lambda: test_round(repo)])


if __name__ == '__main__':
    sys.exit(main())
