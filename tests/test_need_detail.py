#!/usr/bin/env python3
"""F721: an ask's steps and device come from its fields (the ask file), never guessed from the agent's words.

    python3 tests/test_need_detail.py        (no agent, no network)
"""
from __future__ import annotations

import json
from pathlib import Path

from _check import eq, report
from agent_runner import need_detail as N
from _ui_model import fake_run, in_tmp

ASK = 'on the iPhone, open Safari and sign in; then tap Allow: the banner shows'


def test_fields(tmp: Path) -> None:
    """An ask file's `where` and `steps` are the card's device and steps, as written."""
    repo = fake_run(tmp)
    f = repo / '.runner' / 'asks' / 'F9.json'
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({'summary': 'Allow the banner', 'where': 'iPhone 15 Pro',
                             'steps': ['Open Settings', {'text': 'Open the page', 'link': 'https://example.com/x'}]}))
    for label in ('CONFIRM', 'BLOCKED'):
        d = N.detail(label, 'F9', ASK, 'A task', '')
        eq(d['where'], 'iPhone 15 Pro', f'{label}: the device is the ask file\'s')
        eq(d['steps'], ['Open Settings', 'Open the page'], f'{label}: the steps are the ask file\'s')
        eq(d['step_more'][1].get('link'), 'https://example.com/x', f'{label}: a step keeps its link')
        eq(d['summary'], 'Allow the banner', f'{label}: the summary is the ask file\'s')


def test_no_guessing(tmp: Path) -> None:
    """Without the fields, no device and no steps: the words stay as written, unnumbered."""
    fake_run(tmp)
    for label in ('CONFIRM', 'BLOCKED'):
        d = N.detail(label, 'F8', ASK, 'A task', '')
        eq(d['where'], '', f'{label}: no device guessed from "on the iPhone"')
        eq(d['steps'], [], f'{label}: no steps guessed from the wording')
        eq(d['lead'] + d['expect'] if label == 'CONFIRM' else d['lead'],
           ['On the iPhone, open Safari and sign in', 'Tap Allow', 'The banner shows'] if label == 'CONFIRM' else d['lead'],
           f'{label}: the words are still shown, as written')
        eq(any('Tap Allow' in x for x in d['lead']), True, f'{label}: the would-be step is in the lead')


def test_hand_groups(tmp: Path) -> None:
    """F749: the by-hand card's device headings come as groups, never among the numbered steps."""
    fake_run(tmp)
    from agent_runner import outcome
    card = {'summary': '2 checks', 'said': '', 'idea': '', 'options': [],
            'checks': ['Phone:', 'Open the app', 'Anywhere:', 'Read the page'],
            'groups': [{'heading': 'Phone', 'checks': ['Open the app']}, {'heading': 'Anywhere', 'checks': ['Read the page']}]}
    old = outcome.card, outcome.task_of
    outcome.card, outcome.task_of = (lambda c, t: card), (lambda t: 'HAND')
    try:
        d = N.detail('OUTCOME', 'O1', 'checks', 'Try these by hand', '')
    finally:
        outcome.card, outcome.task_of = old
    eq(d['steps'], ['Open the app', 'Read the page'], 'the steps are the checks alone, no heading among them')
    eq([g['heading'] for g in d['groups']], ['Phone', 'Anywhere'], 'the device headings are the groups')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(t) for t in (test_fields, test_no_guessing, test_hand_groups)]))
