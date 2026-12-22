#!/usr/bin/env python3
"""F831: the 'Filtered by the review' fold: rows from a logged close and rewrite, and the page's fold showing both."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, git, report  # noqa: E402

from agent_runner import ui_model_need as N  # noqa: E402
from agent_runner.config import Config  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TMP = Path(tempfile.mkdtemp(prefix='need-filtered-'))


def make_repo() -> Path:
    repo = TMP / 'proj'
    (repo / 'plan').mkdir(parents=True)
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n', encoding='utf-8')
    git(repo, 'init', '-q', '-b', 'main')
    log = Config(repo).notes('need-review.jsonl')
    log.parent.mkdir(parents=True, exist_ok=True)
    rows = [{'id': 'F2:a', 'at': 10, 'action': 'close', 'reason': 'the tests can run here', 'before': 'CONFIRM: run tests',
             'after': ''},
            {'id': 'F3:b', 'at': 20, 'action': 'rewrite', 'reason': 'names code', 'before': 'Rename slot_cfg?',
             'after': 'Rename the slot setting?'},
            {'id': 'F4:c', 'at': 30, 'action': 'keep', 'reason': 'fine', 'before': 'x', 'after': 'x'}]
    log.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    return repo


def test_rows_and_fold():
    rows = N.review_filtered_rows(make_repo())
    eq([r['what'] for r in rows], ['Reworded', 'Closed'], 'close and rewrite, newest first, keep left out')
    check(all(r['reason'] for r in rows), 'each row has its reason', rows)
    eq(rows[0]['after'], 'Rename the slot setting?', 'a rewrite shows the new words')
    eq(N.review_filtered_rows(TMP / 'none'), [], 'no log: no rows')
    if not shutil.which('node'):
        print('  (node missing: page fold skipped)')
        return
    page = ROOT / 'agent_runner/page'
    src = (page / '010-plan.logic.js').read_text(encoding='utf-8').split('\n')[4]  # E_
    src += '\n' + (page / '011-needtries.logic.js').read_text(encoding='utf-8')
    js = src + f'\nprocess.stdout.write(needFilteredFold({json.dumps(rows)}));'
    html = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout
    for want in ('Filtered by the review · 2', 'Closed', 'Reworded', 'the tests can run here', 'names code',
                 'Now: Rename the slot setting?'):
        check(want in html, f'fold shows {want!r}', html)
    eq(subprocess.run(['node', '-e', src + '\nprocess.stdout.write(needFilteredFold([]))'], capture_output=True,
                      text=True, check=True).stdout, '', 'nothing filtered: no fold')


def test_sweep_binds_config():
    """T190: Runner Home's sweep uses the real model, which reads state.C; the sweep points it at the project."""
    from agent_runner import need_review_sweep as S, state
    repo = make_repo() if not (TMP / 'proj').exists() else TMP / 'proj'
    items, S.items = S.items, lambda root: []
    try:
        S.sweep(repo)
    finally:
        S.items = items
    check(state.C is not None and Path(state.C.root).resolve() == repo.resolve(), 'sweep binds the project config',
          getattr(state.C, 'root', None))


if __name__ == '__main__':
    sys.exit(report([test_rows_and_fold, test_sweep_binds_config]))
