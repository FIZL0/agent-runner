"""F830a: the Needs-you reviewer closes a needless ask, rewrites a jargon one, adds a recommended option."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

from agent_runner.need_review import parse_verdict, review_item, reviewed
from agent_runner.plan_question import question_options, with_options

TMP = Path(tempfile.mkdtemp(prefix='need-review-'))


def answer(v):
    calls = []

    def ask(prompt):
        calls.append(prompt)
        return 'Here: ' + json.dumps(v)
    return ask, calls


def test_needless_closed():
    log = TMP / 'a.jsonl'
    ask, calls = answer({'action': 'close', 'reason': 'the gate can run this check here'})
    out = review_item({'id': 'B1', 'question': 'CONFIRM: run the tests'}, ask, log)
    check(out.get('closed') is True, 'a needless ask is closed')
    eq(out.get('close_reason'), 'the gate can run this check here', 'with the reason')
    again = review_item({'id': 'B1', 'question': 'CONFIRM: run the tests'}, ask, log)
    eq(len(calls), 1, 'an item is reviewed once')
    check('closed' not in again, 'the second look changes nothing')
    eq(reviewed(log)['B1']['action'], 'close', 'the verdict is logged')


def test_jargon_rewritten():
    log = TMP / 'b.jsonl'
    ask, _ = answer({'action': 'rewrite', 'reason': 'ids and code', 'question': 'Should the run page show older tasks?',
                     'options': [{'name': 'Yes', 'rec': True}, {'name': 'No'}]})
    out = review_item({'id': 'F2', 'question': 'Should F12 set ui_model.hist_max? [Yes / No]'}, ask, log)
    eq(out['question'], 'Should the run page show older tasks? [Yes (recommended) / No]', 'rewritten in place')
    eq(reviewed(log)['F2']['before'], 'Should F12 set ui_model.hist_max? [Yes / No]', 'the log keeps the words before')


def test_option_added():
    log = TMP / 'c.jsonl'
    ask, _ = answer({'action': 'rewrite', 'reason': 'no option recommended',
                     'options': [{'name': 'Keep the old page'}, {'name': 'Build the new page'},
                                 {'name': 'Build it behind a setting', 'rec': True}]})
    out = review_item({'id': 'K3', 'question': 'Which run page should we build? [Keep the old page / Build the new page]'},
                      ask, log)
    words, opts, _ = question_options(out['question'])
    eq(words, 'Which run page should we build?', 'the words stay')
    eq([o['name'] for o in opts], ['Keep the old page', 'Build the new page', 'Build it behind a setting'], 'option added')
    eq([o['rec'] for o in opts], [False, False, True], 'one recommended')


def test_bad_answer_kept():
    log = TMP / 'd.jsonl'
    out = review_item({'id': 'X4', 'question': 'q?'}, lambda p: 'not json', log)
    eq(out, {'id': 'X4', 'question': 'q?'}, 'no usable verdict keeps the item')
    check('X4' not in reviewed(log), 'and is not logged, so it is tried again')
    check(parse_verdict('{"action": "delete"}') is None, 'an unknown action is no verdict')
    eq(parse_verdict('{"action": "keep"} and {x}')['action'], 'keep', 'braces after the JSON do no harm')
    ask, _ = answer({'action': 'rewrite', 'reason': 'r', 'options': [{'name': 'Later', 'rec': True, 'add': True}]})
    out = review_item({'id': 'X5', 'question': 'Now? [Yes / No]'}, ask, log)
    eq(out['question'], 'Now? [Yes / No / Later (recommended)]', 'only the added option sent keeps the old ones')


def test_reworded_options_replace():
    """B1276: reworded options replace the old ones; an old one stays only beside options marked as added."""
    log = TMP / 'e.jsonl'
    q = 'Restart both checks? [Yes, restart both checks / No, drop both checks]'
    ask, _ = answer({'action': 'rewrite', 'reason': 'plain', 'options': [
        {'name': 'Restart both checks', 'rec': True}, {'name': 'Drop both checks'}]})
    _, opts, _ = question_options(review_item({'id': 'R1', 'question': q}, ask, log)['question'])
    eq([o['name'] for o in opts], ['Restart both checks', 'Drop both checks'], 'two reworded give two')
    eq(sum(o['rec'] for o in opts), 1, 'one recommended')
    ask, _ = answer({'action': 'rewrite', 'reason': 'better one', 'options': [
        {'name': 'Restart one check', 'rec': True, 'add': True}]})
    _, opts, _ = question_options(review_item({'id': 'R2', 'question': q}, ask, log)['question'])
    eq(len(opts), 3, 'one option marked as added to two gives three')
    eq(sum(o['rec'] for o in opts), 1, 'one recommended')


def test_options_roundtrip():
    q = 'Go on? [Yes (recommended) / No] https://example.invalid/p'
    eq(with_options(*question_options(q)), q, 'split and joined back the same')


def test_log_file_uses_run_config():
    """T185: the default log and the real model take the run's config from state (config has no C)."""
    from agent_runner import need_review, state
    old = state.C
    state.C = type('Cfg', (), {'notes': staticmethod(lambda *p: TMP.joinpath('notes', *p))})()
    try:
        eq(need_review.log_file(), TMP / 'notes' / 'need-review.jsonl', 'log file under the run notes')
    finally:
        state.C = old


if __name__ == '__main__':
    sys.exit(report([test_needless_closed, test_jargon_rewritten, test_option_added, test_bad_answer_kept,
                     test_reworded_options_replace, test_options_roundtrip, test_log_file_uses_run_config]))
