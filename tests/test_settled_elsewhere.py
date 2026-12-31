#!/usr/bin/env python3
"""BUG9: a Needs you question about another project's item leaves the page's needs once that item is settled there.
    python3 tests/test_settled_elsewhere.py
"""
import sys
import tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_runner import chat_question, settled_elsewhere as SE  # noqa: E402

Q = 'Should opentennis F20 let Player 1 rearrange local players? [Yes / No]'


class Settled(unittest.TestCase):
    def setUp(self):
        SE._OPEN.clear()
        self.root = Path(tempfile.mkdtemp()) / 'opentennis'
        self.projects = {'opentennis': self.root}

    def test_named_items(self):
        self.assertEqual(SE.named_items(Q, ['opentennis']), [('opentennis', 'F20')])
        self.assertEqual(SE.named_items("opentennis's task B7 and partyboard F1", ['opentennis']), [('opentennis', 'B7')])
        self.assertEqual(SE.named_items('F20 here', ['opentennis']), [])

    def test_open_keeps_it_settled_drops_it(self):
        ids = {'F20', 'B1'}
        self.assertFalse(SE.settled(Q, self.projects, lambda r: ids))
        ids.discard('F20')  # settled in opentennis's own control session
        self.assertTrue(SE.settled(Q, self.projects, lambda r: ids))
        self.assertFalse(SE.settled(Q, self.projects, lambda r: None))  # unreadable plan: kept
        self.assertFalse(SE.settled('Ship it? [Yes / No]', self.projects, lambda r: set()))

    def test_page_needs_list(self):
        ids = {'F20'}
        rows = [{'name': 'c1', 'sid': 's', 'title': 'c1', 'at': 1,
                 'question': {'id': 'q1', 'question': Q, 'options': []}}]
        with mock.patch.object(SE, 'other_projects', lambda: self.projects), \
                mock.patch.object(SE, 'open_ids', lambda r: ids), \
                mock.patch.object(chat_question, 'needs', lambda sid: {}), \
                mock.patch.object(chat_question, 'dropped_needs', lambda: []), \
                mock.patch.object(chat_question, 'settled_elsewhere',
                                  lambda t: SE.settled(t, self.projects, lambda r: ids)):
            self.assertEqual([r['id'] for r in chat_question.chat_needs(rows)], ['q1'])
            ids.clear()
            self.assertEqual(chat_question.chat_needs(rows), [])

    def test_real_plan(self):
        import subprocess
        self.root.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        todo = self.root / 'plan' / 'TODO.md'
        todo.parent.mkdir()
        todo.write_text('# Next\n\n- [ ] **F20** let Player 1 rearrange local players\n', encoding='utf-8')
        self.assertFalse(SE.settled(Q, self.projects))
        todo.write_text('# Next\n\n- [x] **F20** let Player 1 rearrange local players\n', encoding='utf-8')
        SE._OPEN.clear()
        self.assertTrue(SE.settled(Q, self.projects))


if __name__ == '__main__':
    unittest.main()
