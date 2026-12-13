#!/usr/bin/env python3
"""F780: a task whose session left its work uncommitted goes back in the pool up to `[run] retries` times, its brief
names the leftover branch, and after the last retry it is blocked under Needs you.

    python3 tests/test_leftover_retry.py        (no network; a few seconds of git)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import leftover_retry as R, plan as P  # noqa: E402
from agent_runner import state as state_m

TODO = 'plan/TODO.md'


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / TODO).write_text('# TODO\n\n### Next\n\n- [ ] **R1** look | files: a.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\nretries = 2\n',
                                      encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def test_retries(repo: Path) -> None:
    print('nothing saved: no retry; saved: two retries, then a person')
    eq(R.limit(), 2, 'retries read from runner.toml')
    eq(R.again('R1', ''), False, 'nothing saved: no retry')
    eq(R.brief_line('R1'), '', 'no leftover: no brief line')
    git(repo, 'branch', 'leftover/R1', 'main')
    git(repo, 'branch', 'leftover/R1-2', 'main')
    has(R.brief_line('R1'), 'leftover/R1-2', 'the brief names the newest leftover')
    eq(R.again('R1', 'leftover/R1'), True, 'first retry')
    eq(R.again('R1', 'leftover/R1-2'), True, 'second retry')
    R.tick('main')
    check('R1' in P.open_ids(P.lines(repo / TODO)) and not P.asks(repo / TODO), 'not blocked while retries remain')
    eq(R.again('R1', 'leftover/R1-3'), False, 'past the last: no retry')
    R.tick('main')
    a = [x for x in P.asks(repo / TODO) if x[1] == 'R1']
    eq([x[0] for x in a], ['DECIDE'], 'blocked under Needs you')
    has(str(a), 'leftover/R1-3', 'it names the saved work')
    eq(git(repo, 'status', '--porcelain', '--', TODO), '', 'committed')
    eq(R._read(), {}, 'the record is cleared')


def test_with_no_commits(repo: Path) -> None:
    print('B1117: 3 no-commit sessions that saved work: 2 retries, brief names wip/<ID>, leftover_retry blocks')
    from agent_runner import no_commits as NC
    git(repo, 'branch', 'wip/R1', 'main')
    eq(R.again('R1', 'wip/R1'), True, 'session 1 saved on wip/R1: retry 1')
    NC.ended('R1', 'left work', 'main')
    has(R.brief_line('R1'), 'wip/R1', 'retry 1 brief starts from wip/R1')
    eq(R.again('R1', 'wip/R1'), True, 'session 2: retry 2')
    NC.ended('R1', 'left work', 'main')
    eq(NC.stuck('main'), {}, 'no_commits does not stop it during the retries')
    NC.tick('main')
    check(not P.asks(repo / TODO), 'not blocked by no_commits after 2 sessions')
    eq(R.again('R1', 'wip/R1'), False, 'session 3: past the last retry')
    NC.ended('R1', 'left work', 'main')
    NC.tick('main')
    R.tick('main')
    a = [x for x in P.asks(repo / TODO) if x[1] == 'R1']
    eq(len(a), 1, 'blocked once')
    has(str(a), 'saved work on wip/R1', "leftover_retry's own DECIDE")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = make_repo(Path(td).resolve())
        state_m.init(repo)
        res = report([lambda: test_retries(repo)])
    with tempfile.TemporaryDirectory() as td:
        repo = make_repo(Path(td).resolve())
        state_m.init(repo)
        return report([lambda: test_with_no_commits(repo)]) or res


if __name__ == '__main__':
    sys.exit(main())
