#!/usr/bin/env python3
"""F611: goal tasks held for a person's OK show under Needs you (Merge / Not yet) and on the run page."""
from __future__ import annotations
from unittest import mock
import sys
from _check import FAILED, check, eq
from agent_runner import ui_model as U  # noqa: E402

CARD = {'id': 'F5', 'label': 'DECIDE', 'goal': 'G1', 'what': 'Merge F5, done toward goal G1 "x", now that you have seen it?',
        'answers': ['Merge', 'Not yet']}
ROW = {'task': 'F5', 'goal': 'G1', 'text': 'x'}
mock.patch('agent_runner.asks.C', mock.Mock(notes=lambda: '/nonexistent')).start()

with mock.patch('agent_runner.asks.goal_held_cards', return_value=[CARD]):
    rows = U.goal_held_needs()
eq([r['id'] for r in rows], ['F5'], 'one item per held card')
eq([a['value'] for a in rows[0]['answers']], ['Merge', 'Not yet'], 'Merge and Not yet buttons')

with mock.patch('agent_runner.asks.goal_held_cards', return_value=[CARD]), \
        mock.patch.object(U, '_needs_rows_plain', return_value=([], [])):
    needs, _ = U.needs_rows([], None)
eq([n['id'] for n in needs], ['F5'], 'held card under Needs you')

got = []
with mock.patch('agent_runner.goal_loop.held_rows', return_value=[ROW]), \
        mock.patch('agent_runner.asks.answer_goal_held', side_effect=lambda t, x: got.append((t, x)) or 'F5 merges'):
    r = U.ACTIONS['answer']('F5', 'Merge', True)
eq(got, [('F5', 'Merge')], 'the button calls asks.answer_goal_held')
check(r['ok'] and r.get('gone') == 'F5', 'Merge takes the item off')

with mock.patch('agent_runner.goal_loop.held_rows', return_value=[ROW]):
    eq(U.goal_held_rows(), [ROW], 'held rows for the run page')

sys.exit(1 if FAILED else 0)
