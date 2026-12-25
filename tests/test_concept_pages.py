#!/usr/bin/env python3
"""F457: Concepts lists every page served at /concept/<ID> whose task is still open, not only concepts."""
from __future__ import annotations

import datetime as dt
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402

TODO = """# TODO
- [ ] **F1** Film the videos to watch | files: a.py
- [x] **F2** An old report
- [~] **K3** Pick a layout
- [ ] **F4** No page at all
"""


class Fake:
    def __init__(self, d: Path):
        self.d, self.todo = d, d / 'TODO.md'

    def notes(self, *parts):
        return self.d.joinpath('notes', *parts)


def test_pages_are_listed():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / 'TODO.md').write_text(TODO, encoding='utf-8')
        (d / 'notes' / 'concepts').mkdir(parents=True)
        for tid in ('F1', 'F2', 'K3'):
            (d / 'notes' / 'concepts' / f'{tid}.html').write_text('<h2>Option A</h2>', encoding='utf-8')
        waiting = [('CONCEPT', 'K3', 'K3', 'waiting for your OK', '/concept/K3', 'Pick a layout', False, '')]
        with mock.patch.object(U.S, 'C', Fake(d)), mock.patch.object(U.need_detail, 'task_lines', lambda: {}):
            needs, cs = U.needs_rows(waiting, dt.datetime.now())
            eq([c['id'] for c in cs], ['K3', 'F1'], 'the concept once, the open task\'s page, not the done one')
            f1 = cs[1]
            check(f1['page'] and f1['title'].startswith('Film the videos') and f1['copy'].endswith('F1.html')
                  and not f1['waits'], 'the page row has its title and local copy, with no .url file', f1)
            check(not cs[0].get('page'), 'the concept row is unchanged', cs[0])
            snap = W.with_extras({'concepts': cs})
            eq(snap['concepts'][1]['options'], [], 'no Pick/OK on a page row')
            waiting.append(('CONFIRM', 'F1', '', 'watch them', '', 'Film', False, ''))
            needs, cs = U.needs_rows(waiting, dt.datetime.now())
            eq([c['id'] for c in cs], ['K3'], 'B1218: a page whose task has a Needs you item stays on that item')
            check('F1' in [n['id'] for n in needs], 'its Needs you item is still there', needs)


def test_research_page_is_no_concept():
    """B1218: an R task's kept findings page with a DECIDE is a Needs you item, not a concept; a K concept still is."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / 'TODO.md').write_text(TODO + '- [ ] **R147** Spare research\n', encoding='utf-8')
        (d / 'notes' / 'concepts').mkdir(parents=True)
        for tid in ('K3', 'R147'):
            (d / 'notes' / 'concepts' / f'{tid}.html').write_text('<h2>Option A</h2>', encoding='utf-8')
        waiting = [('CONCEPT', 'K3', 'K3', 'waiting for your OK', '/concept/K3', 'Pick a layout', False, ''),
                   ('DECIDE', 'R147', '', 'DECIDE: which fix? [A / B]', '', 'Spare research', False, '')]
        with mock.patch.object(U.S, 'C', Fake(d)), mock.patch.object(U.need_detail, 'task_lines', lambda: {}):
            needs, cs = U.needs_rows(waiting, dt.datetime.now())
        eq([c['id'] for c in cs], ['K3'], 'only the real concept is in Concepts')
        check('R147' in [n['id'] for n in needs], 'the research DECIDE is in Needs you', needs)


def test_chat_pages_are_listed():
    """B875: a page a chat published has no task, and is listed while recent."""
    import os
    import time
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        filed = '- [x] **K90** Filed by a chat: /concept/chat1abc /concept/chat1def /concept/chat1old\n'  # B881
        (d / 'TODO.md').write_text(TODO + filed, encoding='utf-8')
        c = d / 'notes' / 'concepts'
        c.mkdir(parents=True)
        (c / 'chat1rep.html').write_text('<title>A status report</title>', encoding='utf-8')
        (c / 'chat1abc.html').write_text('<title>One Work page</title>', encoding='utf-8')
        (c / 'chat1def.html').write_text('<p>no title</p>', encoding='utf-8')
        old = c / 'chat1old.html'
        old.write_text('<title>Old</title>', encoding='utf-8')
        os.utime(old, (time.time() - 30 * 86400,) * 2)
        with mock.patch.object(U.S, 'C', Fake(d)), mock.patch.object(U.need_detail, 'task_lines', lambda: {}):
            _, cs = U.needs_rows([], dt.datetime.now())
        eq([(r['id'], r['title']) for r in cs], [('chat1abc', 'One Work page'), ('chat1def', 'A page from a chat')],
           'recent chat pages listed, with their title; an old one not')
        check(all(r['page'] and r['copy'].endswith('.html') for r in cs), 'they are page rows', cs)


def test_local_page_link():
    """B886: publish-page prints a link that opens the local copy: the device site's /p/KEY/ address first, with the
    token, else the run's own link; never a bare /concept/<ID>."""
    from agent_runner import page_copy as PC
    site = ['https://h.ts.net:8771/p/agent-runner/?t=TOK']
    eq(PC.local_page_link('chat1ab', site=site, own='http://127.0.0.1:5/?t=X'),
       'https://h.ts.net:8771/p/agent-runner/concept/chat1ab?t=TOK', 'the device site link, with /p/KEY/')
    eq(PC.local_page_link('K3', site=[], own='http://127.0.0.1:5/?t=X'), 'http://127.0.0.1:5/concept/K3?t=X',
       "no device site: the run's own link")
    eq(PC.local_page_link('K3', site=[], own=''), '', 'no link at all: empty')


def test_concepts_use_the_real_thing():
    """F583: guide concepts and a K brief both say: start from real screenshots, in the app's style, before and after."""
    from agent_runner import brief as B
    from agent_runner.guide_topics import TOPICS
    for name, text in (('guide concepts', TOPICS['concepts']), ('K brief', B.CONCEPT_PROMPT)):
        flat = ' '.join(text.split())
        for part in ('real screenshots', 'dark mode', 'docs/STYLE.md', 'before and after',
                     'hand mock-up only for what does not exist yet'):
            check(part in flat, f'{name} says {part!r}')


if __name__ == '__main__':
    raise SystemExit(report([test_pages_are_listed, test_chat_pages_are_listed, test_local_page_link,
                             test_concepts_use_the_real_thing, test_research_page_is_no_concept]))
