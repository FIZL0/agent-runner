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


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = make_repo(Path(td).resolve())
        state_m.init(repo)
        return report([lambda: test_retries(repo)])


if __name__ == '__main__':
    sys.exit(main())
