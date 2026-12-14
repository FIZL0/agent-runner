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
    print('B1117: retries = 2 gives two retries (3 sessions) before no_commits blocks; the brief takes wip/<ID>')
    from agent_runner import no_commits as N
    (repo / TODO).write_text('# TODO\n\n### Next\n\n- [ ] **R2** look | files: b.py\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'R2')
    git(repo, 'branch', 'wip/R2', 'main')
    # session 1 ends with no commits; the runner saved its work on wip/R2 (loop: again, then merge_in's ended)
    eq(R.again('R2', 'wip/R2'), True, 'session 1: retry 1')
    N.ended('R2', 'left work', 'main')
    eq(N.stuck('main'), {}, 'after session 1: not stuck')
    has(R.brief_line('R2'), 'wip/R2', 'retry 1 brief starts from wip/R2')
    eq(R.again('R2', 'wip/R2-2'), True, 'session 2: retry 2')
    N.ended('R2', 'left work', 'main')
    eq(N.stuck('main'), {}, 'after session 2 (retry 2 of 2 pending): no_commits does not block')
    eq(R.again('R2', 'wip/R2-3'), False, 'session 3: past the last retry')
    N.ended('R2', 'left work', 'main')
    R.tick('main')
    a = [x for x in P.asks(repo / TODO) if x[1] == 'R2']
    eq([x[0] for x in a], ['DECIDE'], 'leftover_retry blocks it')
    has(str(a), 'saved work', "leftover_retry's own DECIDE shows")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = make_repo(Path(td).resolve())
        state_m.init(repo)
        return report([lambda: test_retries(repo), lambda: test_with_no_commits(repo)])


if __name__ == '__main__':
    sys.exit(main())
