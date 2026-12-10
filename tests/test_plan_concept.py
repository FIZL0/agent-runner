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


def _card_js(src: str, n: dict) -> str:
    """B1062: the Needs you card's concept part, drawn by node from the page's conceptQuestionHTML in `src`."""
    import re
    import shutil
    import subprocess
    if not shutil.which('node'):
        return None
    fn = re.search(r'^function conceptQuestionHTML\(n,btns\)\{.*?^\}', src, re.S | re.M)[0]
    js = ("const I={ext:''},esc=s=>String(s),conceptFrame=n=>n.frame?'<iframe>':'';" + fn
          + f';console.log(conceptQuestionHTML({__import__("json").dumps(n)},"<b>A</b>"))')
    return subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60).stdout


def test_concept_no_copy_b1062():
    print('plan: B1062 a concept with no kept copy shows its link, or offers to republish; one with neither is refused')
    from agent_runner.ui_model_concept import concept_page_link
    from agent_runner import done_refusals as DR
    from unittest import mock
    url = 'https://claude.ai/artifact/F4gzuVfja4SgLgteK5yQzS'
    row = {'label': 'CONCEPT', 'id': 'F512', 'concept': 'K18', 'url': '', 'what': f'waiting for your OK on {url}'}
    eq(concept_page_link(row), {'pagelink': url}, 'the link in its line is its page link')
    eq(concept_page_link({**row, 'what': 'waiting for your OK'}), {'nopage': True}, 'neither: nopage')
    eq(concept_page_link({**row, 'frame': 'concept/K18'}), {}, 'a framed one needs nothing')
    src = (Path(__file__).resolve().parent.parent / 'agent_runner/page/140-plan.js').read_text(encoding='utf-8')
    out = _card_js(src, {**row, 'pagelink': url})
    if out is None:
        print('  (no node here: card drawing skipped)')
    else:
        check(f'href="{url}"' in out and 'Open the options page' in out, 'the card links the page', out)
        out = _card_js(src, {**row, 'nopage': True})
        check('data-about="republish:K18"' in out and 'Ask the chat to republish the page' in out,
              'the card offers the republish', out)
    with tempfile.TemporaryDirectory() as tmp:
        from agent_runner import state as S
        root = Path(tmp)
        git(root, 'init', '-q')
        S.init(root)
        a = mock.Mock(id='K5', artifact='/concept/K5', blocked=None)
        check(DR.artifact_refusal(a), 'done --artifact /concept/K5 with no kept copy is refused')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        r = run(root, 'plan', 'concept', 'X', '--page', '/concept/K5', env=env)
        check(r.returncode == 2 and '--page <the page' in r.stderr, 'plan concept with no link and no copy is refused',
              r.stdout + r.stderr)


if __name__ == '__main__':
    import sys
    sys.exit(report([test_concept_file_f719, test_concept_no_copy_b1062]))
