#!/usr/bin/env python3
"""F719: `plan concept --file <the page>` keeps a local copy at <notes>/concepts/<id>.html, and its card frames it.

    python3 tests/test_plan_concept.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from _check import check, eq, git, report, run


def test_concept_file_f719():
    print('plan: F719 plan concept --file keeps the page as the concept\'s local copy')
    from agent_runner import state as S
    from agent_runner import ui_model as U
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, 'init', '-q')
        (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(root, 'add', '-A'); git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        page = root / 'page.html'
        page.write_text('<h1>Courts</h1><h2>Option A</h2><p>List.</p><h2>Option B</h2><p>Map.</p>', encoding='utf-8')
        url = 'https://claude.ai/public/artifacts/abc'
        eq(run(root, 'plan', 'concept', 'Court finder', '--page', url, '--file', str(root / 'nope.html'),
               env=env).returncode, 2, 'a missing --file is refused')
        r = run(root, 'plan', 'concept', 'Court finder', '--page', url, '--file', str(page), env=env)
        check(r.returncode == 0, 'plan concept --file goes through', r.stdout + r.stderr)
        cdir = root / '.runner' / 'concepts'
        eq((cdir / 'K1.html').read_text(encoding='utf-8'), page.read_text(encoding='utf-8'), 'the copy is kept')
        eq((cdir / 'K1.url').read_text(encoding='utf-8').strip(), url, 'its URL beside it')
        S.init(root)
        eq(U.concept_frame({'label': 'CONCEPT', 'id': 'F1', 'concept': 'K1'}), 'concept/K1', 'its card frames it')


if __name__ == '__main__':
    import sys
    sys.exit(report([test_concept_file_f719]))
