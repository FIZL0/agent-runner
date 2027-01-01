#!/usr/bin/env python3
"""Concept tasks: the page, its build, the OK.

    python3 tests/test_plan_concepts.py          (no network, no agent, under a second)

Split out of tests/test_plan.py (C52), with the same checks.
"""
from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report, run

from agent_runner import plan_concepts
from agent_runner import plan  # noqa: E402

def test_concepts():
    print('plan: a concept (K) finishes only with --artifact, its build waits for an OK, approve/revise answer it')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, 'init', '-q')
        (root / 'runner.toml').write_text('[plan]\njournal = "journal"\n', encoding='utf-8')
        git(root, 'add', '-A'); git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        todo, done = root / 'plan' / 'TODO.md', root / 'plan' / 'DONE.md'
        has(run(root, 'plan', 'kinds', env=env).stdout, r'^K  concept', 'K is one of the default kinds')
        r = run(root, 'plan', 'add', 'K', 'settings page layout', '--files', 'src/settings.py', env=env)
        has(r.stdout, 'added K1', 'a concept is filed like any task')

        r = run(root, 'done', 'K1', 'K1: three layouts', '--no-test', env=env)
        eq(r.returncode, 2, 'a K task cannot be done without --artifact')
        has(r.stderr, r'concept task.*\n.*--artifact', 'and the refusal says how to finish it')
        has(todo.read_text(encoding='utf-8'), r'^- \[ \] \*\*K1\*\*', 'nothing ticked')
        eq(run(root, 'done', 'K1', 'K1: x', '--no-test', '--artifact', 'the page', env=env).returncode, 2,
           '--artifact must be a URL')

        url = 'https://claude.ai/code/artifact/aaa'
        r = run(root, 'done', 'K1', 'K1: three layouts', '--no-test', '--artifact', url, env=env)
        check(r.returncode == 0, 'with --artifact it goes through', r.stdout + r.stderr)
        has(r.stdout, r'F1 filed to build it', 'and says which build task it filed')
        has(done.read_text(encoding='utf-8'), r'- \[x\] \*\*K1\*\* .*concept page: ' + re.escape(url),
            'the concept is ticked with its page noted')
        t = todo.read_text(encoding='utf-8')
        has(t, r'^- \[~\] \*\*F1\*\* Build the option a person approves on concept K1\'s page: settings page layout '
               r'\| files: src/settings\.py BLOCKED: waiting for your OK on ' + re.escape(url)
               + r' \(asked \d{4}-\d\d-\d\d \d\d:\d\d\)$',
            'the build task is blocked with the link, on the concept\'s files')
        notes = list((root / 'journal').glob('*-k1-concept/notes.md'))
        check(len(notes) == 1 and url in notes[0].read_text(encoding='utf-8'), 'the link is in the task\'s journal',
              notes)
        eq(git(root, 'status', '--porcelain'), '', 'all of it committed')
        has(run(root, 'plan', 'reopen', env=env).stdout, 'nothing to reopen', 'reopen never frees a build waiting for an OK')
        has(run(root, 'plan', 'waiting', env=env).stdout, r'^CONCEPT  F1  settings page layout  ' + re.escape(url) + r'  \(concept K1\)',
            'plan waiting lists it')

        r = run(root, 'plan', 'revise', 'K1', 'add a dark one', env=env)
        check(r.returncode == 0, 'revise goes through', r.stderr)
        t = todo.read_text(encoding='utf-8')
        has(t, r'^- \[ \] \*\*K1\*\* .*changes asked on ' + re.escape(url) + ': add a dark one', 'revise reopens the concept, noted')
        check('**F1**' not in t, 'and drops the waiting build', t)
        has(done.read_text(encoding='utf-8'), r'- \[x\] \*\*F1\*\* .*dropped: concept K1 sent back', 'archived as dropped')
        check('**K1**' not in done.read_text(encoding='utf-8'), 'the concept left DONE.md')

        url2 = 'https://claude.ai/code/artifact/bbb'
        eq(run(root, 'done', 'K1', 'K1: four layouts', '--no-test', '--artifact', url2, env=env).returncode, 0,
           'the next round finishes the same way')
        r = run(root, 'plan', 'approve', 'K1', 'option B: tabs', env=env)
        has(r.stdout, r'approved: F2 is open', 'approve names the build task it opened')
        has(todo.read_text(encoding='utf-8'),
            r'^- \[ \] \*\*F2\*\* .*\| files: src/settings\.py — approved \(' + re.escape(url2) + r'\): option B: tabs — the person already chose: build',
            'approve unblocks the build with the choice noted')
        t = todo.read_text(encoding='utf-8')
        check('BLOCKED' not in t.split('**F2**')[1].split('\n')[0], 'F834a: the build is open, no new DECIDE', t)
        from agent_runner.option_tasks import _APPROVED
        m = _APPROVED.search(t.split('**F2**')[1].split('\n')[0])
        eq(m and m.group(1), 'option B: tabs', 'F834a: the choice still reads back alone')
        eq(run(root, 'plan', 'approve', 'K1', env=env).returncode, 1, 'nothing waits any more: refused')
        eq(git(root, 'status', '--porcelain'), '', 'approve and revise commit themselves in the main checkout')

        (root / 'runner.toml').write_text('[plan.kinds]\nF = "feature"\nB = "bug"\n', encoding='utf-8')
        with open(todo, 'a', encoding='utf-8') as f:
            f.write('- [ ] **K9** kitchen sink\n')
        r = run(root, 'done', 'K9', 'K9: sink', '--no-test', env=env)
        check(r.returncode == 0, 'a repo whose kinds lack K has no concepts: K9 is done as any task', r.stderr)


def test_concept_shown():
    print('plan: F108 a concept page shown inline is filed done, waits for an OK, and approve queues its build')
    from agent_runner import state as S
    from agent_runner import status as ST
    from agent_runner import ui_model as U
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, 'init', '-q')
        (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(root, 'add', '-A'); git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        todo, done = root / 'plan' / 'TODO.md', root / 'plan' / 'DONE.md'
        url = 'https://claude.ai/artifact/1CoELB891EqJhHmNGNJgVK'
        eq(run(root, 'plan', 'concept', 'Run picker colours', env=env).returncode, 2, 'no --page: refused')
        eq(run(root, 'plan', 'concept', 'Run picker colours', '--page', 'the page', env=env).returncode, 2,
           '--page must be a URL')
        cdir = root / '.runner' / 'concepts'
        cdir.mkdir(parents=True)
        (cdir / 'F9.html').write_text('<h1>Colours</h1><p>Two ways.</p><h2>Option A</h2><p>Bright.</p>'
                                      '<h2>Option B</h2><p>Muted.</p>', encoding='utf-8')
        (cdir / 'F9.url').write_text(url + '\n', encoding='utf-8')
        r = run(root, 'plan', 'concept', 'Run picker colours', '--page', url, '--files', 'web/picker.css', env=env)
        check(r.returncode == 0, 'plan concept goes through', r.stdout + r.stderr)
        concept_options = U.concept_options
        check((cdir / 'K1.html').is_file() and (cdir / 'K1.url').read_text(encoding='utf-8').strip() == url,
              'B882: the K gets the copy publish-page kept of its claude.ai page')
        check(len(concept_options(str(cdir / 'K1.html'))) == 2, 'B882: and its options are found',
              concept_options(str(cdir / 'K1.html')))
        (cdir / 'K1.html').unlink()
        from agent_runner.config import Config
        eq(plan.concept_copy_backfill(Config(root), done), ['K1'], 'B882: backfill gives an earlier concept its copy')
        has(r.stdout, r'concept K1 filed, done: its build F1 waits for the OK on ' + re.escape(url),
            'it names the concept and its waiting build')
        has(done.read_text(encoding='utf-8'), r'- \[x\] \*\*K1\*\* Run picker colours \| files: web/picker\.css.*'
            r'concept page: ' + re.escape(url), 'the concept is ticked with its page noted')
        has(todo.read_text(encoding='utf-8'), r'^- \[~\] \*\*F1\*\* Build the option a person approves on concept '
            r'K1\'s page: Run picker colours \| files: web/picker\.css BLOCKED: waiting for your OK on ' + re.escape(url),
            'its build waits for the OK, as a finished K task leaves it')
        eq(git(root, 'status', '--porcelain'), '', 'committed')

        S.init(root)
        w = ST.waiting_ok()
        eq([(x[0], x[1], x[2], x[4]) for x in w], [('CONCEPT', 'F1', 'K1', url)], 'waiting_ok lists it with its url')
        needs, concepts = U.needs_rows(w, __import__('datetime').datetime.now())
        eq([(c['id'], c['concept'], c['url'], c['title']) for c in concepts],
           [('F1', 'K1', url, 'Run picker colours')], 'the run page Concepts view shows it')
        eq([n['id'] for n in needs], ['F1'], 'and Needs you')

        r = run(root, 'plan', 'approve', 'K1', 'option B: muted', env=env)
        has(r.stdout, r'approved: F1 is open', 'approve on the concept id opens its build')
        has(todo.read_text(encoding='utf-8'), r'^- \[ \] \*\*F1\*\* .* — approved \(' + re.escape(url)
            + r'\): option B: muted — the person already chose', 'the build is queued with the choice noted')

        (root / 'runner.toml').write_text('[plan.kinds]\nF = "feature"\nB = "bug"\n', encoding='utf-8')
        r = run(root, 'plan', 'concept', 'Menu', '--page', url, env=env)
        has(r.stdout, r'^F2 filed: its build F2 waits', 'kinds without K: only the waiting build is filed')
        has(todo.read_text(encoding='utf-8'), r'^- \[~\] \*\*F2\*\* .*BLOCKED: waiting for your OK on ', 'blocked on the OK')

def test_concept_pick_links_f614():
    print('F614: a filed concept page gets one /pick link per option; a tap approves that option once')
    from unittest import mock
    from _web import fake_repo
    from agent_runner import plan as P, state as S, ui_model as U, ui_model_actions as UA, web as W
    with tempfile.TemporaryDirectory() as d, \
            mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME_CONFIG': str(Path(d) / 'no-home')}):
        fake_repo(Path(d))
        cid, build = plan_concepts.concept_shown('tabs or a drawer', 'https://claude.ai/artifact/k1', ['a.py'],
                                     todo=S.C.todo, done=S.C.done)
        copy = S.C.notes('concepts', f'{cid}.html')
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text('<h2>A: tabs</h2><p>x</p><h2>B: drawer (recommended)</h2><p>y</p>', encoding='utf-8')
        https = lambda port, t: [f'https://box.tail.ts.net:8771/?t={t}']
        links = W.pick_links(cid, ['A', 'B'], https=https)
        eq(len(links), 2, 'one link per option')
        check(links[1].startswith(f'https://box.tail.ts.net:8771/pick?id={cid}&k=') and links[1].endswith('&o=B'),
              'a link is the https base /pick?id&k&o', links[1])
        eq(W.pick_links(cid, ['A'], https=lambda port, t: []), [], 'no https address: no links')
        code = re.search(r'&k=([^&]+)', links[1])[1]

        def real_run(argv):
            eq(argv[:2], ['plan', 'approve'], 'the tap runs plan approve')
            plan_concepts.approve(argv[2], argv[3], todo=S.C.todo)
            return 0, 'approved'
        with mock.patch.object(UA, 'RUN', [real_run]):
            eq(W.pick(cid, 'Z', code)[0], 400, 'an option the page lacks is refused')
            st, said = W.pick(cid, 'B', code)
            eq(st, 200, 'the tap approves')
            check('drawer' in said and build in said, 'and says what it approved and starts', said)
            has(S.C.todo.read_text(encoding='utf-8'), rf'\*\*{build}\*\* .*approved .*: B: drawer',
                'the build is open with the choice noted')
            eq(W.pick(cid, 'A', code)[0], 409, 'a second tap changes nothing')


def test_concept_lab_f812():
    print('plan concept --lab: the page is a lab concept (<ID>.lab beside it) and its card links /lab')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, 'init', '-q')
        (root / 'runner.toml').write_text('[plan]\njournal = "journal"\n', encoding='utf-8')
        git(root, 'add', '-A'); git(root, 'commit', '-qm', 'start')
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
        env.pop('AGENT_RUNNER', None)
        page = root / 'look.html'
        page.write_text('<h1>Options</h1>', encoding='utf-8')
        r = run(root, 'plan', 'concept', 'a new look', '--file', str(page), '--lab', env=env)
        eq(r.returncode, 0, 'filed: ' + r.stderr)
        has(r.stdout, r'waits for the OK on /lab/open', 'the build waits on the lab')
        d = root / '.runner' / 'concepts'
        check((d / 'K1.lab').is_file(), 'the lab marker is beside the page')
        check((d / 'K1.html').is_file(), 'the page copy is kept')
        eq((d / 'K1.url').read_text(encoding='utf-8').strip(), '/lab/open', 'its link is /lab')
        rows = plan_concepts.waiting(root / 'plan' / 'TODO.md')
        eq([(w[1], w[2]) for w in rows], [('K1', '/lab/open')], 'the Concepts card links /lab')
        from agent_runner import web_lab
        (d / 'K0.html').write_text('<p>newer, not lab</p>', encoding='utf-8')
        eq(web_lab.concept_page(root), d / 'K1.html', 'the lab opens the lab concept first')
        r = run(root, 'plan', 'concept', 'other', '--page', 'https://claude.ai/x', '--lab', env=env)
        eq(r.returncode, 2, '--lab with only a claude.ai page is refused: the lab needs a copy')


def test_short_label_b1267():
    from agent_runner.plan_concepts import short_title
    eq(short_title('Lite: Installed sometimes shows only the size'), 'Lite: Installed sometimes shows only the size', 'short label kept')
    eq(short_title('Run page status: Foo bar'), 'Run page status: Foo bar', 'three-word label kept')
    eq(short_title('The run page is slow when loading many rows: Fix it now'), 'The run page is slow when loading many rows', 'long lead still splits')


if __name__ == '__main__':
    sys.exit(report([test_concepts, test_concept_shown, test_concept_pick_links_f614, test_concept_lab_f812, test_short_label_b1267]))
