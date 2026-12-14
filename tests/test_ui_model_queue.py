#!/usr/bin/env python3
"""B866: an approved concept stays in Concepts, with its build's state, until its build task lands."""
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

TODO = """# TODO
- [ ] **F473** (follow-up, normal) Build the option a person approves on concept K23's page: Keyboard layout — approved (/concept/K23): option B
- [~] **F474** Build the option a person approves on concept K24's page: Themes
  - blocked: needs the person's go
- [~] **F475** Build the option a person approves on concept K25's page: Waiting
  - blocked: waiting for your OK on /concept/K25
"""


class Fake:
    def __init__(self, d: Path):
        self.d, self.todo = d, d / 'TODO.md'

    def notes(self, *parts):
        return self.d.joinpath('notes', *parts)


def test_approved_concept_stays():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / 'TODO.md').write_text(TODO, encoding='utf-8')
        (d / 'notes' / 'concepts').mkdir(parents=True)
        for tid in ('K23', 'K24', 'K25'):
            (d / 'notes' / 'concepts' / f'{tid}.html').write_text('<h2>Option A</h2>', encoding='utf-8')
        with mock.patch.object(U.S, 'C', Fake(d)), mock.patch.object(U.need_detail, 'task_lines', lambda: {}):
            _, cs = U.needs_rows([], dt.datetime.now())
            eq([(c['id'], c['build'], c['building']) for c in cs], [('K23', 'F473', 'building'), ('K24', 'F474', 'parked')],
               'approved concepts listed with their build; the one still waiting for an OK is not')
            check(cs[0]['copy'].endswith('K23.html') and cs[0]['title'].endswith('(approved: building F473)')
                  and cs[0]['approved'] == 'approved: building F473', 'page link and mark', cs[0])
            (d / 'TODO.md').write_text(TODO.replace('[ ] **F473**', '[x] **F473**'), encoding='utf-8')
            _, cs = U.needs_rows([], dt.datetime.now())
            eq([c['id'] for c in cs], ['K24'], 'gone once its build lands')
            waiting = [('BLOCKED', 'F474', '', 'needs the person', '', 'Themes', False, '')]
            _, cs = U.needs_rows(waiting, dt.datetime.now())
            check(cs[-1]['id'] == 'K24' and cs[-1]['waits'], 'a parked build with a Needs you item says so', cs)


def test_chat_pages_only_when_filed():
    """B881: a chat's report page shows under History (B886); a page the chat filed as a concept shows."""
    Q = U
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for cid in ('chat1a', 'chat2b'):
            (d / f'{cid}.html').write_text(f'<title>{cid}</title>', encoding='utf-8')
        files = sorted(d.glob('*.html'))
        filed = Q.filed_chat_pages(['- [x] **K9** Themes', '  - page: /concept/chat2b'])
        rows = Q.chat_page_rows(files, set(), filed=filed)
        eq([(r['id'], bool(r.get('history'))) for r in rows], [('chat1a', True), ('chat2b', False)],
           'B886: the filed concept is a concept row, the report is under History')
        eq([bool(r.get('history')) for r in Q.chat_page_rows(files, set())], [True, True], 'no filed: all History')


def test_history_rows():
    """F516: a done or dropped concept whose page file is still there shows under History, newest first; one whose
    file is gone does not; an open one is no history row."""
    import os
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for n, cid in enumerate(('K1', 'K2', 'K3', 'K5')):
            (d / f'{cid}.html').write_text('<h2>A</h2>', encoding='utf-8')
            os.utime(d / f'{cid}.html', (1000 + n, 1000 + n))
        files = sorted(d.glob('*.html'))
        ls = ['- [-] **K2** Dropped one', '- [ ] **K3** Still open', '- [x] **K5** Done here']
        done = ['- [x] **K1** Built one', '- [x] **K4** No page left']
        rows = U.history_rows(files, ls, done, {'K5x'})
        eq([r['id'] for r in rows], ['K5', 'K2', 'K1'], 'past concepts with pages, newest first')
        check(all(r['history'] and r['copy'].endswith(r['id'] + '.html') for r in rows), 'grayed rows keep View', rows)
        eq([r['id'] for r in U.history_rows(files, ls, done, {'K5'})], ['K2', 'K1'], 'one shown already is left out')


def test_chat_page_concept_one_row():
    """B934: a done concept whose page is /concept/chat<id>, with its build open, is one Concepts row, not two."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / 'TODO.md').write_text("# TODO\n- [ ] **F586** Build the option a person approves on concept K32's page: "
                                   "Scheduled tasks\n", encoding='utf-8')
        (d / 'DONE.md').write_text('# Done\n- [x] **K32** Scheduled tasks\n  - page: /concept/chat15bc0c9d7\n',
                                   encoding='utf-8')
        (d / 'notes' / 'concepts').mkdir(parents=True)
        (d / 'notes' / 'concepts' / 'chat15bc0c9d7.html').write_text('<title>Sched</title>', encoding='utf-8')
        fake = Fake(d)
        fake.done = d / 'DONE.md'
        with mock.patch.object(U.S, 'C', fake), mock.patch.object(U.need_detail, 'task_lines', lambda: {}):
            _, cs = U.needs_rows([], dt.datetime.now())
        eq([(c['id'], c.get('build')) for c in cs], [('K32', 'F586')], 'one row: the concept, with its build')
        check(cs[0]['copy'].endswith('chat15bc0c9d7.html'), 'the row views the chat page', cs)


def test_outcome_history():
    """F604: a landed task's outcome kept in its history shows on its History row."""
    import json
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / 'notes' / 'outcome-history').mkdir(parents=True)
        (d / 'notes' / 'outcome-history' / 'F1.json').write_text(json.dumps(
            {'result': 'partial', 'checks': [], 'leftover': '', 'why': 'the rest is filed as F2'}), encoding='utf-8')
        (d / 'notes' / 'outcome-history' / 'B3.json').write_text(json.dumps(
            {'result': 'check skipped', 'checks': ['tap it on the iPhone'], 'leftover': '',
             'why': 'the skipped check is a by-hand device check'}), encoding='utf-8')
        with mock.patch.object(U.S, 'C', Fake(d)):
            rows = U.with_outcomes([{'id': 'F1'}, {'id': 'B3'}, {'id': 'F9'}])
        eq(rows[0].get('outcome'), 'Ended partial: the rest is filed as F2.', 'partial with its follow-up')
        eq(rows[1].get('outcome'), 'Not checked: tap it on the iPhone: the skipped check is a by-hand device check.',
           'skipped by-hand check')
        check('outcome' not in rows[2], 'no outcome kept: none shown', rows[2])
        (d / 'notes' / 'outcome-landed').mkdir(parents=True)
        (d / 'notes' / 'outcome-landed' / 'F9.json').write_text(json.dumps({'did': 'added it'}), encoding='utf-8')
        with mock.patch.object(U.S, 'C', Fake(d)):
            eq(U.with_outcomes([{'id': 'F9'}])[0].get('did'), 'added it', 'F720: the Landed line carries its result')


if __name__ == '__main__':
    raise SystemExit(report([test_approved_concept_stays, test_chat_pages_only_when_filed, test_history_rows,
                             test_chat_page_concept_one_row, test_outcome_history]))
