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


B808 = ('Publish the new computer setup command, so free installs finish setup by themselves? I recommend yes. '
        '(asked with run ask: your answer resumes its session)')


def answers(*vs):
    calls = []

    def ask(prompt):
        calls.append(prompt)
        return json.dumps(vs[min(len(calls), len(vs)) - 1])
    return ask, calls


def test_decide_without_options_never_kept():
    """B1297c: a keep for a DECIDE with no options is asked again for 2 to 4, one recommended (iFizBox B808)."""
    log = TMP / 'f.jsonl'
    ask, calls = answers({'action': 'keep', 'reason': 'clear enough'},
                         {'action': 'rewrite', 'reason': 'no options', 'options': [
                             {'name': 'Yes, publish it', 'rec': True}, {'name': 'No, not yet'}]})
    out = review_item({'id': 'B808', 'kind': 'decide', 'question': B808}, ask, log)
    eq(len(calls), 2, 'asked once more')
    check('answer options' in calls[1], 'the second ask says why')
    words, opts, _ = question_options(out['question'])
    eq([o['name'] for o in opts], ['Yes, publish it', 'No, not yet'], 'B808 gets its options')
    eq(sum(o['rec'] for o in opts), 1, 'one recommended')
    check(words.startswith('Publish the new computer setup command'), 'its words stay')
    ask, calls = answers({'action': 'keep', 'reason': 'only their words', 'open': True})
    out = review_item({'id': 'O1', 'kind': 'decide', 'question': 'What should the new page be called?'}, ask, log)
    eq((len(calls), out['question']), (1, 'What should the new page be called?'), 'an open question is kept')
    ask, calls = answers({'action': 'keep', 'reason': 'r'})
    review_item({'id': 'C1', 'kind': 'confirm', 'question': 'CONFIRM: the app opens on the phone'}, ask, log)
    eq(len(calls), 1, 'a CONFIRM is not asked for options')


def test_same_options_refused():
    """B1297c: options that mean the same are refused and asked for once more."""
    log = TMP / 'g.jsonl'
    q = 'DECIDE: What to do with the saved work? [Start it again / Drop it]'
    ask, calls = answers({'action': 'rewrite', 'reason': 'r', 'options': [
        {'name': 'Start it again', 'rec': True}, {'name': 'Drop it'}, {'name': 'Drop'}]},
        {'action': 'rewrite', 'reason': 'r', 'options': [{'name': 'Start it again', 'rec': True}, {'name': 'Drop it'}]})
    out = review_item({'id': 'D1', 'kind': 'decide', 'question': q}, ask, log)
    eq(len(calls), 2, 'asked once more')
    eq([o['name'] for o in question_options(out['question'])[1]], ['Start it again', 'Drop it'], 'no answer twice')
    ask, calls = answers({'action': 'rewrite', 'reason': 'r', 'options': [
        {'name': 'Drop it', 'rec': True}, {'name': 'Drop'}, {'name': 'Keep it'}]})
    out = review_item({'id': 'D2', 'kind': 'decide', 'question': q}, ask, log)
    eq(len(calls), 2, 'only once more')
    eq([o['name'] for o in question_options(out['question'])[1]], ['Drop it', 'Keep it'], 'still same ones folded')


if __name__ == '__main__':
    sys.exit(report([test_needless_closed, test_jargon_rewritten, test_option_added, test_bad_answer_kept,
                     test_reworded_options_replace, test_options_roundtrip, test_log_file_uses_run_config,
                     test_decide_without_options_never_kept, test_same_options_refused]))
