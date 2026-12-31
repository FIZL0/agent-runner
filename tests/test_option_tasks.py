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
check(not [p for p in root.iterdir() if p.name != O.ANSWERED], 'nothing left behind, claim files too')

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


def refused_kind_b1159() -> None:
    print('B1159: an option whose task names no kind of task')
    r = Path(tempfile.mkdtemp())
    qq = 'Should the demo app drop its old login page?'
    O.store(qq, {'Yes': [['fix', 'drop it', '--files', 'a.py'], ['F', 'new login']], 'No': [['F', 'keep it']]}, 'login', r)
    check('Yes' in O.flagged(qq, r) and 'Yes' not in O.counts(qq, r), 'the option with kind fix is flagged, no button count')
    check(O.counts(qq, r) == {'No': 1}, 'a valid option still counts')
    got = []
    done = O.queue(qq, 'Yes', r, lambda t: got.append(t) or 'F1')
    check(got == [['F', 'new login']] and done == [['F', 'new login']], 'only the valid task is added and returned')
    note = O.answered_note(qq, 'Yes', ['F1'])
    check('NOT queued' in note and 'fix' in note, f'the note names the refusal: {note}')
    r2 = Path(tempfile.mkdtemp())
    O.store(qq, {'Yes': [['fix', 'drop it']]}, 'login', r2)
    check(O.queue(qq, 'Yes', r2, got.append) == [] and not O.queued_already(qq, r2), 'all refused: not settled')
    r3 = Path(tempfile.mkdtemp())
    O.store(qq, {'No': [['F', 'keep it']]}, 'login', r3)
    got3 = []
    check(len(O.queue(qq, 'No', r3, got3.append)) == 1 and O.queue(qq, 'No', r3, got3.append) == [] and len(got3) == 1,
          'a valid kind still queues once')
    check('NOT queued' not in O.answered_note(qq, 'No', ['F2']), 'a clean queue says no refusal')


refused_kind_b1159()


def plan_ask_f802():
    print('F802: plan ask checks each option task as plan add would, then stores it')
    import os
    from _check import git, run
    proj = Path(tempfile.mkdtemp())
    git(proj, 'init', '-q')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(proj)}
    env.pop('AGENT_RUNNER', None)
    for text, files in (("the radar's map names go inside the minimap", 'src/hud.rs'),
                        ('world tiles pop in at once; stream them nearest first', 'src/tiles.rs,src/main.rs'),
                        ('the menu sound plays when a slider moves', 'src/menu.rs,src/main.rs')):
        r = run(proj, 'plan', 'add', 'B', text, '--files', files, env=env)
        check(r.returncode == 0, f'a task to clash with: {r.stderr}')
    qq = 'Should the radar show map names? [Yes (recommended) / No]'
    store_dir = proj / '.runner' / DIR_NAME
    r = run(proj, 'plan', 'ask', qq, '--option', 'Yes', 'fix', 'show names', '--files', 'a.py', env=env)
    check(r.returncode != 0 and "'FIX' is not a kind" in r.stderr.replace("'fix'", "'FIX'") and 'B  ' in r.stderr,
          f'an unknown kind is refused with the kinds listed: {r.stderr}')
    check(not store_dir.exists() or not list(store_dir.glob('*.json')), 'nothing stored')
    dup = ['B', "show the map names inside the radar's minimap", '--files', 'src/hud.rs']
    r = run(proj, 'plan', 'ask', qq, '--option', 'Yes', *dup, env=env)
    check(r.returncode == 3 and 'B1' in r.stderr and '--force' in r.stderr, f'a near-duplicate is refused: {r.stderr}')
    r = run(proj, 'plan', 'ask', qq, '--option', 'Yes', 'F', 'radar names', '--files', 'a.py', '--after', 'Z9', env=env)
    check(r.returncode == 3 and 'Z9' in r.stderr, f'an unknown --after id is refused: {r.stderr}')
    r = run(proj, 'plan', 'ask', qq, '--option', 'Yes', 'F', 'radar names', env=env)
    check(r.returncode == 3 and 'files' in r.stderr, 'a task without files is refused')
    r = run(proj, 'plan', 'ask', qq, '--option', 'Yes', *dup, '--force', '--option', 'Yes', 'feature',
            'a toggle for the radar names', '--files', 'src/menu.rs', '--after', 'B1', env=env)
    check(r.returncode == 0 and 'stored 2' in r.stdout, f'a valid ask stores: {r.stdout}{r.stderr}')
    check(O.counts(qq, store_dir) == {'Yes': 2}, 'found by the question as shown')
    check(O.stored(qq, store_dir)['Yes'][1][0] == 'F', 'the kind word stored as its letter')
    os.environ['AGENT_RUNNER_REPO'] = str(proj)
    os.environ.pop('AGENT_RUNNER', None)
    try:
        done = O.queue(qq, 'Yes', store_dir)
    finally:
        os.environ.pop('AGENT_RUNNER_REPO', None)
    todo = (proj / 'plan' / 'TODO.md').read_text()
    check(len(done) == 2 and 'a toggle for the radar names' in todo, f'a tap queues them: {done} {O.REFUSED}')
    other = Path(tempfile.mkdtemp())
    git(other, 'init', '-q')
    r = run(other, 'plan', 'ask', 'Keep the radar tidy?', '--option', 'Yes', 'C', 'tidy the radar', '--files', 'b.py',
            '--project', str(proj), env={k: v for k, v in env.items() if k != 'AGENT_RUNNER_REPO'})
    check(r.returncode == 0 and O.counts('Keep the radar tidy?', store_dir) == {'Yes': 1}, f'--project stores there: {r.stderr}')
    # B1220: it names the ask, and --replace rewords it in place
    r = run(proj, 'plan', 'ask', 'Which dump?', '--option', 'Retail', 'T', 'bench retail', '--files', 'c.py', '--name', 'dump', env=env)
    check(r.returncode == 0 and 'asked as dump' in r.stdout and '--replace dump' in r.stdout, f'named: {r.stdout}{r.stderr}')
    r = run(proj, 'plan', 'ask', 'Retail or demo dump for the bench?', '--option', 'Demo', 'T', 'bench demo', '--files', 'c.py',
            '--replace', 'dump', env=env)
    check(r.returncode == 0 and r.stdout.startswith('replaced 1') and O.counts('Which dump?', store_dir) == {}
          and O.counts('Retail or demo dump for the bench?', store_dir) == {'Demo': 1}, f'replaced: {r.stdout}{r.stderr}')
    r = run(proj, 'plan', 'ask', 'Go?', '--option', 'Yes', 'T', 'x y', '--files', 'c.py', '--replace', 'nope', env=env)
    check(r.returncode == 2 and 'nope' in r.stderr, 'an unknown --replace name is refused')


DIR_NAME = O.DIR
plan_ask_f802()


def answered_kept_b1274():
    """B1274: a chat question answered with a tap stays answered once drop_option_tasks has swept its file."""
    import time
    from agent_runner import asks
    print('B1274: an answered chat question stays answered after its option file is swept')
    d = Path(tempfile.mkdtemp())
    od = d / 'option-tasks'
    od.mkdir()
    (d / 'TODO.md').write_text('# TODO\n')

    class C:
        todo = str(d / 'TODO.md')

        def notes(self, name, f):
            return d / name / f
    cq = 'Should the chat keep its button answers?'
    O.store(cq, {'Yes': [['F', 'keep them']]}, 'chat', od)
    check(len(O.queue(cq, 'Yes', od, lambda t: 'F1')) == 1, 'the tap queues the task')
    check(O.queued_already(cq, od), 'answered at once')
    check(asks.drop_option_tasks(C(), time.time() + 8 * 86400) == 1, 'swept 8 days later')
    check(O.queued_already(cq + ' [Yes / No]', od), 'still answered after the sweep')
    check(not O.queued_already('Another chat question?', od), 'another question is not')


answered_kept_b1274()
raise SystemExit(1 if FAILED else 0)
