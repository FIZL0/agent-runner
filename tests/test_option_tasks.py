"""F192d: the option-tasks store: store, counts, queue once, drop."""
from __future__ import annotations

import tempfile
from pathlib import Path

from _check import FAILED, check

from agent_runner import option_tasks as O

root = Path(tempfile.mkdtemp())
q = 'Should the demo app keep its old login page?'
print('store and counts')
O.store(q, {'Yes': [['F', 'keep it', '--files', 'a.py'], ['T', 'test it']], 'No': []}, 'demo login', root)
check(O.counts(q + ' [Yes (recommended) / No]', root) == {'Yes': 2}, 'counts by the question words, bracket left out')
check(O.counts('Another question?', root) == {}, 'another question has none')
print('queue once')
added = []
check(len(O.queue(q, 'Yes', root, added.append)) == 2, 'the option queues its two tasks')
check(added[0] == ['F', 'keep it', '--files', 'a.py'], 'with its plan add arguments')
check(O.queue(q, 'Yes', root, added.append) == [] and len(added) == 2, 'a second tap adds nothing')
check(O.queue(q, 'No', root, added.append) == [], 'an option without tasks queues nothing')
print('drop')
check(O.drop(q, root) == 1 and O.counts(q, root) == {}, 'dropped once answered')
print('replaced')
O.store(q, {'Yes': [['F', 'old']]}, 'first', root)
O.store(q, {'Yes': [['F', 'new']], 'No': [['C', 'drop it']]}, 'second', root)
check(O.stored(q, root)['Yes'] == [['F', 'new']] and len(list(root.glob('*.json'))) == 1, 'storing again replaces')
check(O.drop(q, root) == 1 and O.counts(q, root) == {}, 'dropped once replaced by the answer')
check(not list(root.iterdir()), 'nothing left behind, claim files too')

print('F613: a DECIDE about a filed concept')
d = Path(tempfile.mkdtemp())
todo, done = d / 'TODO.md', d / 'DONE.md'
todo.write_text("# TODO\n\n### Next\n\n"
                "- [~] **F5** Build the option a person approves on concept K4's page: Free Apple ID walkthrough"
                " — BLOCKED: waiting for your OK on https://x.test/k4\n"
                "- [ ] **F6** Build the option a person approves on concept K7's page: Dark mode colours"
                " — approved (https://x.test/k7): Option B\n")
done.write_text('# DONE\n')
r = O.concept_about('Which free Apple ID walkthrough should iFizBox show? [Video / Steps]', todo, done)
check(r and r['concept'] == 'K4' and r['waits'], 'found by its title, still waiting')
check(O.concept_about('Go with K7 now? [Yes / No]', todo, done)['answer'] == 'Option B', 'found by its id, answered')
check(O.concept_about('Ship the release today? [Yes / No]', todo, done) is None, 'another question is about none')
notes = []
qs = [('a', 'Which free Apple ID walkthrough should iFizBox show?'), ('b', 'K7: which dark palette?'),
      ('c', 'Ship the release today?')]
keep, went = O.concept_asks('c3', qs, todo, done, lambda t, x: notes.append((t, x)), root)
check(keep == [qs[2]], 'only the question about no concept is filed')
check(went == ['F5', 'K7'] and len(notes) == 1 and notes[0][0] == 'F5', "the waiting concept's item gets the question")
told = O.take_notes('c3', root)
check(len(told) == 1 and 'Option B' in told[0], "the answered concept files nothing; the chat hears its answer")
O.concept_asks('c3', qs, todo, done, lambda t, x: notes.append((t, x)), root)
check(O.take_notes('c3', root) == [], 'told once')

print('B1022: found by the needs item id, or by normalized wording, when the saved wording differs from the shown')
r2 = Path(tempfile.mkdtemp())
O.store('Should the demo app keep its old "login" page?', {'Yes (recommended)': [['F', 'keep it']], 'No': []},
        'by-item', r2, item='F77')
shown = 'Demo app: keep the old login page, or drop it? [Yes / No]'
check(O.counts(shown, r2, item='F77') == {'Yes': 1}, 'counts by the item id, shown option names')
added = []
check(len(O.queue(shown, 'Yes', r2, added.append, item='F77')) == 1 and added == [['F', 'keep it']],
      'a tap on the shown option queues its task')
check(O.queue(shown, 'Yes', r2, added.append, item='F77') == [], 'once')
check(O.drop(shown, r2, item='F77') == 1, 'dropped by the item id')
r3 = Path(tempfile.mkdtemp())
(r3 / 'old.json').write_text('{"question": "Should the demo app keep its old \\u201clogin\\u201d page?",'
                             ' "options": {"Yes (recommended)": [["F", "keep it"]]}}')
added = []
check(len(O.queue('Should the demo app keep its old "login" page ?  [Yes / No]', 'Yes', r3, added.append)) == 1,
      'an old file without an item id: found by normalized wording and option')
r4 = Path(tempfile.mkdtemp())
O.store('Keep the login page?', {'Yes': [['F', 'keep']]}, 'chat', r4)
O.store('Other question?', {'Yes': [['F', 'other']]}, 'other', r4, item='F9')
check(O.stamp([('F88', 'a', 'Keep the login page? [Yes / No]')], r4) == 1, 'a filed DECIDE stamps its item id')
added = []
check(O.queue('Demo: drop or keep the old sign-in screen? [Yes / No]', 'Yes', r4, added.append, item='F88') == [['F', 'keep']],
      'after the stamp, wholly other shown wording still queues by the item id')
check(O.counts('Other question?', r4, item='F1') == {}, "another item's file is not found by its wording")


def answered_chat_card_b1098() -> None:
    """B1098: a chat's option-tasks question (its Needs you card, never filed as a plan item) still queues its option
    an hour later, after other items settled (`asks.drop_option_tasks`); answered with a button or typed words, it is
    settled and gone from Needs you."""
    import json
    import os
    import time
    from contextlib import ExitStack
    from unittest import mock

    from test_chat_question import done_tool, say, you
    from test_chat_question_need import World, home
    from _check import eq
    from _ui_model import in_tmp
    from agent_runner import asks, plan, state as S, ui_model_chat as UC

    def go(tmp: Path) -> None:
        with ExitStack() as env:
            w = World(tmp, env)
            w.clear()
            d = S.C.notes(O.DIR, 'x').parent
            d.mkdir(parents=True, exist_ok=True)
            q = 'Should the runner merge research text edits without asking?'
            data = {'question': q, 'options': {'Yes, queue it (recommended)': [['F', 'merge research text edits']],
                                               'No, keep holding': []}}
            f = d / 'research-docs.json'
            f.write_text(json.dumps(data), encoding='utf-8')
            wr = {'type': 'assistant', 'uuid': 'u7', 'message': {'role': 'assistant', 'content': [
                {'type': 'tool_use', 'id': 'tw', 'name': 'Write', 'input': {'file_path': str(f), 'content': json.dumps(data)}}]}}
            w.add(you('why was that held?'), wr, done_tool(), say('I put that choice under Needs you.', 'u8'))
            eq([r['question'] for r in home(w)], [q], 'the chat question is a Needs you card')
            old = time.time() - 3600
            os.utime(f, (old, old))  # asked an hour ago
            asks.clear_ask('B1')  # another item settles meanwhile
            check(f.exists(), "its stored tasks stay while the chat's question waits")
            added: list = []
            real = plan.main
            with mock.patch.object(plan, 'main', lambda a: added.append(a[1:]) or print('added F9') or 0
                                   if a[:1] == ['add'] else real(a)):
                r = UC.option_queue('c6', q, 'Yes, queue it')
            eq((r['ok'], added), (True, [['F', 'merge research text edits']]), 'the button queues its task')
            eq(home(w), [], 'answered with the button: settled, gone from Needs you')
            q2 = 'Should the runner also merge changelog edits?'
            data2 = {'question': q2, 'options': {'Yes': [['F', 'changelog']], 'No': []}}
            f2 = d / 'changelog.json'
            f2.write_text(json.dumps(data2), encoding='utf-8')
            wr2 = {**wr, 'uuid': 'u9', 'message': {'role': 'assistant', 'content': [
                {'type': 'tool_use', 'id': 'tw2', 'name': 'Write', 'input': {'file_path': str(f2), 'content': json.dumps(data2)}}]}}
            later = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(time.time() + 60))  # after the tap's queued line
            w.add(*({**x, 'timestamp': later} for x in (you('and the changelog?'), wr2, done_tool(), say('That one is under Needs you too.', 'u10'))))
            eq([r['question'] for r in home(w)], [q2], 'a second question is a card')
            w.add(you('yes, but only for docs/'))  # 'Answer in your words' sends this to the chat
            eq(home(w), [], 'answered in typed words: settled, gone from Needs you')
    in_tmp(go)()


answered_chat_card_b1098()
raise SystemExit(1 if FAILED else 0)
