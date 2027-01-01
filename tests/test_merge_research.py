#!/usr/bin/env python3
"""Research tasks at the merge (`merge_research`, split from test_merge.py by C123).

    python3 tests/test_merge_research.py        (no network; a second of git)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, report

from agent_runner import state as m_state  # noqa: E402
from _names import share, value  # noqa: E402
from agent_runner import merge as M  # noqa: E402


def patched(**vals):
    """Set runner names (in every module that holds them) for a block; give back a function that restores."""
    saved = {k: value(k) for k in vals}
    share(**vals)
    return lambda: share(**saved)


def test_research_queues(tmp: Path):
    print('F744: research whose diff changes code: approve off lands the findings and queues the rest; on, it asks')
    repo = tmp / 'research'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **R1** research one | files: plan/r1.md\n'
                                       '- [ ] **R2** research two | files: plan/r2.md\n'
                                       '- [ ] **R3** research three | files: plan/r3.md\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    for tid in ('R1', 'R2'):
        git(repo, 'checkout', '-q', '-b', f'task/{tid}')
        (repo / f'plan/{tid.lower()}.md').write_text('findings\n', encoding='utf-8')
        (repo / 'a.py').write_text(f'# a by {tid}\n', encoding='utf-8')
        (repo / f'{tid.lower()}.py').write_text('x = 1\n', encoding='utf-8')
        (repo / 'docs').mkdir(exist_ok=True)
        (repo / f'docs/{tid.lower()}.md').write_text('a doc note\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', f'{tid}: findings and code')
        git(repo, 'checkout', '-q', 'main')
    m_state.init(repo)
    said = []
    from agent_runner import research_queue as RQ
    asks = RQ.asks
    eq(asks(), False, 'approve is off here')
    restore = patched(log=lambda msg, *a, **k: said.append(msg))
    try:
        eq(sorted(M.research_code('R1', 'main')), ['a.py', 'r1.py'], 'R1 changes code')
        eq(M.research_held('R1', 'main'), None, 'approve off: R1 is not held')
        eq(sorted(git(repo, 'diff', '--name-only', 'main...task/R1').split()), ['docs/r1.md', 'plan/r1.md'], 'task/R1 keeps its findings and Markdown (F755)')
        eq(sorted(git(repo, 'diff', '--name-only', 'main...wip/R1').split()), ['a.py', 'docs/r1.md', 'plan/r1.md', 'r1.py'],
           'the whole work is kept on wip/R1')
        todo = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
        line = next((l for l in todo.splitlines() if 'wip/R1' in l), '')
        check('files: a.py,r1.py' in line and '[ ] **R1**' in todo, 'a follow-up names the other files; R1 stays open', todo)
        check(any('landing only its findings, the rest queued as' in m for m in said), 'one run-log line says so', said)
        eq(git(repo, 'status', '--porcelain'), '', 'the plan change is committed')
        RQ.asks = lambda: True
        try:
            why = M.research_held('R2', 'main') or ''
        finally:
            RQ.asks = asks
        check('blocked on a person' in why, 'approve on: R2 is held', why)
        check('Ship these changes?' in (repo / 'plan/TODO.md').read_text(encoding='utf-8'), 'with the card', why)
        eq(git(repo, 'diff', '--name-only', 'main...task/R2').split(), ['a.py', 'docs/r2.md', 'plan/r2.md', 'r2.py'], 'task/R2 untouched')
        print('F755: a research diff that changes only Markdown beyond its findings is not held')
        git(repo, 'checkout', '-q', '-b', 'task/R3', 'main')
        (repo / 'docs').mkdir(exist_ok=True)
        (repo / 'docs/r3.md').write_text('note\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'R3: a doc note')
        git(repo, 'checkout', '-q', 'main')
        eq(M.research_code('R3', 'main'), [], 'Markdown only is no code')
    finally:
        restore()



def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['CLAUDE_CONFIG_DIR'] = tmp
        return report([lambda: test_research_queues(Path(tmp))])


if __name__ == '__main__':
    sys.exit(main())
