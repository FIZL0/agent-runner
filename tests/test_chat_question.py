"""F192a: the question a chat asks, as /live says it for the question card. B1076: only an option-tasks file asks one.

    python3 tests/test_chat_question.py
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import fake_run, in_tmp
from agent_runner import chat_question as Q, session_now as N, web as W


AT = '2026-11-24T10:00:00.000Z'
ASK = 'Two ways to draw it.\n\nDECIDE: Which look? [Small / Full (recommended) / No change]'
LINK = 'https://omarchy-desktop.example.ts.net:8771/p/iFizBox/concept/F440b'
LONG_Q = ('Should I attach both showcase videos to iFizBox\'s "Watch the new showcase video" item in Needs you, so they play there '
          "(on an iPhone too, though that is untested)? This changes only that item's attachments in the iFizBox project.")
LONG = f'Both are ready.\n\nDECIDE: {LONG_Q} [Attach both videos (recommended) / Leave the item as it is] {LINK}'  # B840
SHOWN = [{'name': 'Full', 'rec': True}, {'name': 'Small', 'rec': False}, {'name': 'No change', 'rec': False}]
LOOK = {'question': 'Which look?', 'options': {'Small': [], 'Full (recommended)': [], 'No change': []}}


def you(text: str) -> dict:
    return {'type': 'user', 'timestamp': AT, 'message': {'role': 'user', 'content': text}}


def say(text: str, uuid: str = 'u1', **more) -> dict:
    return {'type': 'assistant', 'uuid': uuid, 'timestamp': AT,
            'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}]}, **more}


def tool() -> dict:
    return {'type': 'assistant', 'uuid': 'u2', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 't1', 'name': 'Bash', 'input': {'command': 'ls'}}]}}


def asked(data: dict = LOOK, uuid: str = 'u1', name: str = 'look') -> list[dict]:
    """B1076: a chat that asks: it writes option-tasks file `name` with `data`, then says so."""
    w = {**write(f'/r/.runner/option-tasks/{name}.json', data), 'uuid': uuid}
    return [w, done_tool(), say('Two ways to draw it: pick one.', f'{uuid}s')]


def asks(text: str, uuid: str = 'u1', **more) -> list[dict]:
    """B1076: a chat that asks the DECIDE question(s) `text` ends on the way a chat does now: it writes an option-tasks
    file for each (in one entry, `uuid`), then says `text`."""
    calls = []
    for i, a in enumerate(Q.asks_of(text, bare=True)):
        data = {'question': a['question'], 'options': [o['name'] + (' (recommended)' if o['rec'] else '') for o in a['options']]}
        if a.get('page') or a.get('link'):
            data['page'] = a.get('page') or a.get('link')
        calls.append({**write(f'/r/.runner/option-tasks/{uuid}-{i}.json', data)['message']['content'][0], 'id': f'tw{i}'})
    w = {'type': 'assistant', 'uuid': uuid, 'timestamp': AT, 'message': {'role': 'assistant', 'content': calls}, **more}
    return [w, done_tool(), say(text, f'{uuid}s', **more)]


def test_options(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask([you('hi'), *asked()]), {'id': 'u1', 'question': 'Which look?', 'options': SHOWN},
       'the question, and its options with the recommended one first and marked')
    eq([o['name'] for o in Q.ask(asked({'question': 'Go on?', 'options': ['Yes', 'No']}))['options']], ['Yes', 'No'],
       'none recommended: as written')
    eq(Q.ask(asked({'question': 'Which?', 'options': ['A', 'B'], 'page': 'https://claude.ai/x'})),
       {'id': 'u1', 'question': 'Which?', 'options': [{'name': 'A', 'rec': False}, {'name': 'B', 'rec': False}], 'page': 'https://claude.ai/x'},
       'the file\'s page is the page (F582)')
    think = {'type': 'assistant', 'uuid': 'u4', 'message': {'content': [{'type': 'thinking', 'thinking': 'hm'}]}}
    watch = {'type': 'assistant', 'uuid': 'u5', 'message': {'content': [
        {'type': 'tool_use', 'id': 't2', 'name': 'Monitor', 'input': {'command': './run since --follow --needs-you'}}]}}
    eq(Q.ask([*asked(), think, watch])['id'], 'u1', 'thinking, or the standing watch set again, after it: the same question')
    a, b = Q.ask_of(LONG), Q.ask_of(LONG.replace('Which look?', 'Which size?'))
    eq(a['id'] == Q.ask_of(LONG)['id'], True, 'with no uuid the id is the question\'s own')


def test_whole_b840(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask_of(LONG, 'u1'), {'id': 'u1', 'question': LONG_Q, 'options': [
        {'name': 'Attach both videos', 'rec': True}, {'name': 'Leave the item as it is', 'rec': False}], 'page': LINK, 'context': 'Both are ready.'}, 'the whole question')  # B1336: the paragraph before it
    plain = ('word ' * 100).strip() + '?'
    eq(Q.decide_question(f'DECIDE: {plain}'), plain, 'over 240, with no bracket')
    old = Q.cut_question(Q.decide_question(LONG))
    check('…' in old and len(old) <= 240, 'as it was cut before', old)
    eq(Q.ask_of(LONG)['id'], Q.ask_of(f'DECIDE: {old}')['id'], 'with no uuid, it has the id it had then')


def test_none(tmp: Path) -> None:
    fake_run(tmp)
    for why, rows in (
            ('nothing said', []),
            ('a DECIDE line quoted above other words, no file', [say('DECIDE: Which look? [Small / Full (recommended)]\n\nAsked before.')]),
            ('one option', asked({'question': 'Go?', 'options': ['Yes']})),
            ('the person has spoken since', [*asked(), you('Full')]),
            ('the turn goes on', [*asked(), tool()]),
            ('a later answer ends on something else', [*asked(), you('Full'), say('Done.', 'u3')])):
        eq(Q.ask(rows), None, why)


def test_subagent(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask([*asked(), say('Looked.', 'side', isSidechain=True)])['id'], 'u1', "a subagent's words are not the chat's")
    side = {**asked(uuid='u7')[0], 'isSidechain': True}
    eq(Q.ask([side, say('Looked.', 'u8')]), None, "a subagent's file asks nothing")


def test_live(tmp: Path) -> None:
    """/live carries it, read again as the transcript grows."""
    fake_run(tmp)
    f = tmp / 't.jsonl'

    def add(*rows: dict) -> None:
        with open(f, 'a', encoding='utf-8') as o:
            o.writelines(json.dumps(d) + '\n' for d in rows)
    add(*asked())
    with mock.patch.object(N, 'record', lambda n: {'status': 'idle'}), \
            mock.patch.object(N, 'transcript', lambda n, r: str(f)):
        eq([N.live('c2')['ask']['options'] for _ in range(2)], [SHOWN, SHOWN], 'on every read')
    with mock.patch.object(N, 'record', lambda n: {'status': 'busy'}), \
            mock.patch.object(N, 'transcript', lambda n, r: str(f)):
        eq(N.live('c2')['ask']['options'], SHOWN, 'while it works too')
        add({'type': 'queue-operation', 'operation': 'enqueue', 'timestamp': AT, 'content': 'Full'})
        eq((N.live('c2')['ask'], N.live('c2')['queued']), (None, 1), 'an answer that is queued')
        add({'type': 'queue-operation', 'operation': 'dequeue', 'timestamp': AT})
        add(you('Full'))
        eq(N.live('c2')['ask'], None, 'answered')
    g = tmp / 's.jsonl'
    g.write_text(''.join(json.dumps(d) + '\n' for d in asked()), encoding='utf-8')
    with mock.patch.object(N, 'record', lambda n: {'status': 'idle'}), \
            mock.patch.object(N, 'transcript', lambda n, r: str(g)):
        eq(N.live('s2')['ask'], None, 'a slot is no chat')
    with mock.patch.object(N, 'record', lambda n: {}):
        eq(N.live('c9')['ask'], None, 'no such session')


ABOUT = 'About your question “Which look?” (not my answer): '


def queued(text: str) -> dict:
    return {'type': 'attachment', 'uuid': 'q', 'timestamp': AT,
            'attachment': {'type': 'queued_command', 'prompt': text, 'commandMode': 'prompt'}}


def test_about(tmp: Path) -> None:
    """F430: messages about the question, and the replies to them, leave it open."""
    fake_run(tmp)
    q, why = asked(), you(ABOUT + 'why?')
    stop = you('[Request interrupted by user]')
    for what, rows in (
            ('the message', [*q, why]),
            ('the reply', [*q, why, tool(), say('Because.', 'u3')]),
            ('more of them', [*q, why, say('Because.', 'u3'), you(ABOUT + 'and?'), say('So.', 'u4')]),
            ('typed in as a paste', [*q, you(f'\n\n<pasted_content id="1a2b">\n{ABOUT}why?\n</pasted_content id="1a2b">\n'), say('So.', 'u4')]),
            ('typed during the reply', [*q, why, tool(), queued(ABOUT + 'and?'), say('So.', 'u4')]),
            ('a reply that was stopped', [*q, why, tool(), stop]),
            ('a slash command', [*q, why, say('Because.', 'u3'), you('<command-name>/compact</command-name>'), say('ok', 'u4')])):
        eq((Q.ask(rows) or {}).get('id'), 'u1', f'still asked after {what}')
    for what, rows in (
            ('an answer in other words', [*q, why, say('Because.', 'u3'), you('blue'), say('ok', 'u4')]),
            ('an about-message naming an option', [*q, you(ABOUT + 'Full'), say('ok', 'u4')]),
            ('one typed during the reply', [*q, why, tool(), queued('blue'), say('Blue then.', 'u3')]),
            ('an answer, then words about it', [*q, you('Full'), say('Done.', 'u3'), why, say('Because.', 'u4')]),
            ('the words later in a message', [*q, you('I wrote: ' + ABOUT + 'why?'), say('ok', 'u4')])):
        eq(Q.ask(rows), None, f'no longer asked after {what}')
    later = asked({'question': 'Which size?', 'options': ['Big', 'Little']}, 'u5', 'size')
    eq(Q.ask([*q, why, *later])['id'], 'u5', 'another question takes its place')
    eq(Q.ask([*q, why, *later, you(ABOUT + 'and?'), say('So.', 'u6')])['id'], 'u5', 'and stays in it')


def test_about_live(tmp: Path) -> None:
    """F430: /live says it as the messages go in; a read of the file anew (a reload, another device) says the same."""
    fake_run(tmp)
    f = tmp / 't.jsonl'

    def add(*rows: dict) -> None:
        with open(f, 'a', encoding='utf-8') as o:
            o.writelines(json.dumps(d) + '\n' for d in rows)

    def op(what: str, text: str = '') -> dict:
        return {'type': 'queue-operation', 'operation': what, 'timestamp': AT, **({'content': text} if text else {})}

    def asked_now() -> tuple:
        N._TASKS.clear()
        d = N.live('c2')
        return (d['ask'] or {}).get('id'), d['queued']
    with mock.patch.object(N, 'transcript', lambda n, r: str(f)):
        with mock.patch.object(N, 'record', lambda n: {'status': 'busy'}):
            add(*asked(), you(ABOUT + 'why?'), tool(), op('enqueue', ABOUT + 'and?'))
            eq(asked_now(), ('u1', 1), 'words about it that are queued leave it open')
            add(op('enqueue', 'blue'))
            eq(asked_now(), (None, 2), 'an answer queued after them')
            add(op('remove', 'blue'), op('dequeue'))
        with mock.patch.object(N, 'record', lambda n: {'status': 'idle'}):
            add(say('Because.', 'u3'))
            eq(asked_now(), ('u1', 0), 'the reply leaves it open')
            add(you('blue'), say('Blue then.', 'u4'))
            eq(asked_now(), (None, 0), 'answered in the terminal')


def test_twice_in_one_entry_b1076(tmp: Path) -> None:
    """A file written twice in one entry keeps its first id."""
    fake_run(tmp)
    c = write('/r/.runner/option-tasks/a.json', LOOK)['message']['content'][0]
    e = {'type': 'assistant', 'uuid': 'w9', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [c, {**c, 'id': 'tw2'}]}}
    eq([a['id'] for a in Q.open_asks([you('x'), e, done_tool(), say('ok', 'w10')])], ['w9'], 'one question, the entry\'s id')


def test_about_words(tmp: Path) -> None:
    fake_run(tmp)
    js = (W.PAGE_DIR / '024-questionchat.logic.js').read_text(encoding='utf-8')
    check(f"QUESTION_ABOUT='{Q.ABOUT}', QUESTION_NOT='{Q.NOT}'" in js, 'the page words it as /live reads it')


SETUP_Q = ("Should agent-runner's setup agent chat (finding the test command and preparing task worktrees) also open as a chat on "
           'the run page, not only in the terminal that ran setup?')


def test_after_named_b891(tmp: Path) -> None:
    fake_run(tmp)
    first = asked({'question': 'Should first run ask for the test command?', 'options': ['Yes', 'No']}, 'u1', 'first')
    rows = [*first, you(Q.answered_with('Should first run ask for the test command?', 'Yes')),
            *asked({'question': SETUP_Q, 'options': ['Yes, on the run page too', 'No, terminal only']}, 'u2', 'setup')]
    eq([(a['id'], a['question'], [o['name'] for o in a['options']]) for a in Q.open_asks(rows)],
       [('u2', SETUP_Q, ['Yes, on the run page too', 'No, terminal only'])], 'an earlier named answer closes no later question')
    eq(Q.open_asks([*rows, you(Q.answered_with(SETUP_Q, 'Yes'))]), [], 'its own named answer closes it')


def test_several_files_b1076(tmp: Path) -> None:
    """Two option-tasks files in one turn: two questions; a named answer closes only its own."""
    fake_run(tmp)
    size = {'question': 'Which size?', 'options': ['Big', 'Little']}
    two = {'type': 'assistant', 'uuid': 'w2', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {**write('/r/.runner/option-tasks/a.json', LOOK)['message']['content'][0], 'id': 'ta'},
        {**write('/r/.runner/option-tasks/b.json', size)['message']['content'][0], 'id': 'tb'}]}}
    rows = [you('hi'), two, done_tool(), say('Two questions.', 'w3')]
    eq([(a['id'], a['question']) for a in Q.open_asks(rows)], [('w2', 'Which look?'), ('w2#2', 'Which size?')], 'both, in order')
    eq([a['question'] for a in Q.open_asks([*rows, you(Q.answered_with('Which look?', 'Full')), say('ok', 'w4')])],
       ['Which size?'], 'the named one closes')
    again = [*rows, *asked(LOOK, 'w5', 'a')]
    eq([a['question'] for a in Q.open_asks(again)], ['Which size?', 'Which look?'], 'a file written again asks once')


def test_option_tap_b925(tmp: Path) -> None:
    """A tap that queues an option's stored tasks answers the chat's question: it leaves /live and Needs you."""
    from agent_runner import option_tasks as O, ui_model as UC
    fake_run(tmp)
    f = tmp / 't.jsonl'
    f.write_text(''.join(json.dumps(d) + '\n' for d in asked()), encoding='utf-8')
    O.store('Which look?', {'Full': [['F', 'draw it full', '--files', 'a.py']]}, 'c2-look')
    added: list = []
    with mock.patch.object(N, 'record', lambda n: {'status': 'idle'}), \
            mock.patch.object(N, 'transcript', lambda n, r: str(f)):
        eq(N.live('c2')['ask']['options'], SHOWN, 'open before the tap')
        rows = [{'name': 'c2', 'sid': '', 'title': 'c2', 'question': N.live('c2')['ask'], 'at': 0}]
        with mock.patch.object(O, '_plan_add', lambda t: added.append(t) or 'F1'):
            eq(UC.option_queue('c2', 'Which look?', 'Full')['ok'], True, 'queued')
            eq(UC.option_queue('c2', 'Which look?', 'Full')['ok'], False, 'a second tap adds nothing')
        eq(len(added), 1, 'queued once')
        eq((N.live('c2')['ask'], N.live('c2')['asks']), (None, []), 'answered in /live')
        eq(Q.chat_needs(rows), [], 'not under Needs you')
    eq(len(O.take_notes('c2')), 1, 'the answer note waits for the next turn')


COURT = {'question': 'Which court?', 'options': ['Clay (recommended)', 'Grass']}


def test_passed_by_b965(tmp: Path) -> None:
    """A question the person passes by with a new topic stays open; picking its option settles it."""
    fake_run(tmp)
    rows = [you('hi'), *asked(), you('add a 3D court background'), *asked(COURT, 'u3', 'court')]
    eq(Q.ask(rows)['id'], 'u3', 'the last question is the open one')
    eq([a['id'] for a in Q.passed_by(rows)], ['u1'], 'the first is passed by, still open')
    eq([a['id'] for a in Q.passed_by(rows + [you('Full, please'), say('ok')])], ['u3'],
       'a later pick of its option settles it (the court one it passed by stays)')
    eq(Q.passed_by([you('hi'), *asked(), you('Small'), *asked(COURT, 'u3', 'court')]), [], 'an answer is no pass-by')
    check(Q.passed_by([you('hi'), *asked(), you('yes, go')]) != [], 'F676: a yes in words is no answer: it stays waiting')
    eq([a['question'] for a in Q.passed_by([you('hi'), say('DECIDE: Which look? [Full / Small]'), you('something else')])], ['Which look?'],
       'B1157: a DECIDE line with no file is passed by too, still open')


def test_concept_page_b1010(tmp: Path) -> None:
    """A file's question naming a K item filed with only a claude.ai page (no local copy) and no link: its card has that page."""
    from agent_runner import state as S
    fake_run(tmp)
    S.C.done.write_text('# DONE\n\n- [x] **K23** concept: court looks; concept page: https://claude.ai/public/artifacts/abc\n',
                          encoding='utf-8')
    a = Q.ask(asked({'question': 'Which court look for K23?', 'options': ['Clay (recommended)', 'Grass']}))
    eq((a.get('page'), a.get('concept')), ('https://claude.ai/public/artifacts/abc', 'K23'), 'the filed page, linked')
    eq('page' in Q.ask(asked({'question': 'Which court look for K99?', 'options': ['Clay', 'Grass']})), False,
       'an unknown K item: no page')


def test_concept_other_question_b1030(tmp: Path) -> None:
    """A question naming a filed concept but asking a question of its own stays a card; one restating the pick folds."""
    from agent_runner import option_tasks as O
    fake_run(tmp)
    k45 = {'concept': 'K45', 'build': 'F9', 'title': 'all-projects page', 'waits': True, 'answer': '', 'text': ''}
    other = Q.ask(asked({'question': 'Which extras should the all-projects page rework (concept K45, option A) include?',
                         'options': ['A with all 8 extras', 'A with quick answer, stuck runs, usage, pin and hide', 'Plain A only']}),
                  bare=True)
    pick = Q.ask(asked({'question': 'Which option for K45?', 'options': ['A (recommended)', 'Option B', 'C']}), bare=True)
    with mock.patch.object(O, 'concept_about', lambda q, *a, **k: k45):
        rows = [{'name': 'c177', 'sid': '', 'title': 'c177', 'question': q, 'at': 0} for q in (other, pick)]
        eq([r['question'] for r in Q.chat_needs(rows)], [other['question']], 'the other question stays; the pick folds')


def write(path: str, data: dict) -> dict:
    return {'type': 'assistant', 'uuid': 'w1', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 'tw', 'name': 'Write', 'input': {'file_path': path, 'content': json.dumps(data)}}]}}


def done_tool() -> dict:
    return {'type': 'user', 'timestamp': AT, 'message': {'role': 'user', 'content': [
        {'type': 'tool_result', 'tool_use_id': 'tw', 'content': 'File created'}]}}


def test_option_file_b1061(tmp: Path) -> None:
    """A chat's question comes from the option-tasks file it wrote, not from words in its reply."""
    fake_run(tmp)
    data = {'question': 'Which build for the phone?', 'options': {'Beta (recommended)': [['F', 'beta']], 'Keep it': []}}
    inline = 'Two ways. Which build for the phone: Beta or keep it?'
    rows = [you('ship it?'), write('/r/.runner/option-tasks/phone.json', data), done_tool(), say(inline, uuid='u9')]
    a = Q.ask(rows, bare=True)
    eq(a and (a['question'], a['options']), ('Which build for the phone?',
       [{'name': 'Beta', 'rec': True}, {'name': 'Keep it', 'rec': False}]), 'the file gives the question and its buttons')
    eq(Q.ask(rows)['question'], 'Which build for the phone?', 'not only bare')
    got = Q.chat_needs([{'name': 'c3', 'sid': '', 'title': 'c3', 'question': a, 'at': 0}])
    eq([(r['chat'], r['question'], len(r['options'])) for r in got], [('c3', 'Which build for the phone?', 2)], 'a Needs you item')
    eq(Q.ask([you('ship it?'), say(inline)], bare=True), None, 'reply text alone gives none')
    listed = [you('x'), write('/r/.runner/option-tasks/l.json', {'question': 'Go?', 'options': ['Yes', 'No']}), done_tool(), say('ok')]
    eq([o['name'] for o in Q.ask(listed)['options']], ['Yes', 'No'], 'options as a list of names')
    eq(Q.ask(rows + [you('Beta')], bare=True), None, 'answered: gone')
    eq(Q.ask([you('x'), write('/r/notes/other.json', data), done_tool(), say(inline)], bare=True), None, 'another file: none')
    on_disk = tmp / 'option-tasks' / 'q.json'
    on_disk.parent.mkdir(parents=True)
    on_disk.write_text(json.dumps(data))
    edit = {'type': 'assistant', 'uuid': 'e1', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 'te', 'name': 'Edit', 'input': {'file_path': str(on_disk)}}]}}
    eq(Q.ask([you('x'), edit, done_tool(), say(inline)], bare=True)['question'], 'Which build for the phone?', 'an edit: read from disk')


def test_no_file_decide_lines_b1157(tmp: Path) -> None:
    """B1157 (was B1076's 'no file, no question'): a reply ending on DECIDE lines with options while the turn wrote no
    option-tasks file (sa-local-runner control 24 lost 3 questions so) still asks them under Needs you, with buttons.
    A turn that wrote a file asks only what its files ask; a DECIDE line with no bracket, or one quoted above other
    words, asks nothing."""
    fake_run(tmp)
    end = ('Ready.\n\nDECIDE: Which build for the phone? [Beta (recommended) / Keep it]\n'
           'DECIDE: Should the runner keep the old logs? [Yes / No (recommended)]')
    rows = [you('ship it?'), tool(), done_tool(), say(end, uuid='u1')]
    got = Q.ask(rows) and Q.open_asks(rows)
    eq([(a['id'], a['question'], [o['name'] for o in a['options']]) for a in got or []],
       [('u1', 'Which build for the phone?', ['Beta', 'Keep it']), ('u1#2', 'Should the runner keep the old logs?', ['No', 'Yes'])],
       'each DECIDE line asks, with its buttons')
    needs = Q.chat_needs([{'name': 'c24', 'sid': '', 'title': 'c24', 'questions': got, 'at': 0}])
    eq([(r['chat'], r['question'], len(r['options'])) for r in needs],
       [('c24', 'Which build for the phone?', 2), ('c24', 'Should the runner keep the old logs?', 2)], 'Needs you rows')
    eq(Q.ask(rows + [you('Beta')]), None, 'answered: gone')
    eq(Q.ask([you('x'), say('DECIDE: Which build for the phone?')]), None, 'no bracket: no card in the chat')
    # B1157a: Needs you (bare) still gets a DECIDE line with no bracket, as a question answered in words
    eq((Q.ask([you('x'), say('DECIDE: Which build for the phone?', uuid='u2')], bare=True) or {}).get('question'),
       'Which build for the phone?', 'no bracket: still asks under Needs you')
    eq(Q.ask([you('x'), say('DECIDE: Go? [Yes / No]\n\nI asked that earlier.')]), None, 'quoted above other words: none')
    eq(Q.ask([you('x'), tool()]), None, 'the turn goes on: none')


def test_relative_concept_link_b1182(tmp: Path) -> None:
    """B1182: a DECIDE ending on a bare '/concept/K55' (control 263) is that filed concept's card: frame concept/K55,
    concept K55, the run-page address as its page, and the path is not left in the question's words."""
    from agent_runner import state as S
    fake_run(tmp)
    S.C.notes('concepts').mkdir(parents=True, exist_ok=True)
    S.C.notes('concepts', 'K55.html').write_text('<h1>Tray icon</h1>', encoding='utf-8')
    a = Q.ask_of('DECIDE: Which tray icon should agent-runner get? [Robot (recommended) / Gear] /concept/K55')
    eq((a.get('frame'), a.get('concept'), a.get('page'), a.get('question')),
       ('concept/K55', 'K55', '/concept/K55', 'Which tray icon should agent-runner get?'), 'the concept card')
    S.C.notes('concepts', 'K55.html').unlink()
    S.C.todo.write_text('# TODO\n\n- [ ] **K55** concept: tray icon\n', encoding='utf-8')
    b = Q.ask_of('DECIDE: Which tray icon? [Robot / Gear] /concept/K55')
    eq((b.get('concept'), b.get('page')), ('K55', '/concept/K55'), 'no copy: still that concept, its run-page link')


def test_live_transcript_t78(tmp: Path) -> None:
    """T78: a real Claude Code chat's transcript (haiku, `claude -p`, its Write of an option-tasks file and a reply
    ending with a DECIDE line): the question and options come from the file it wrote, the Write entry's uuid its id."""
    fake_run(tmp)
    rows = [json.loads(line) for line in (Path(__file__).parent / 'fixtures' / 'chat_question_live_t78.jsonl').read_text().splitlines() if line.strip()]
    a = Q.ask(rows)
    eq((a or {}).get('question'), 'Should the project add a dark mode to its settings page?', 'the file\'s question')
    eq([o['name'] for o in (a or {}).get('options') or []], ['Yes, add dark mode', 'No, skip dark mode'], 'the file\'s options')
    eq((a or {}).get('id'), 'bae967c3-4bfe-481d-aab5-6f562c27a718', 'the Write entry asks')
    eq(Q.ask(rows + [you('Yes, add dark mode')]), None, 'answered, it closes')


def test_two_at_once_b1129(tmp: Path) -> None:
    """B1129: an answer that ends on two questions, each its own option-tasks file whose options queue nothing (as
    chat c254's dead Tailscale forwards and K54 close): two cards in Home's Needs you, read as the snapshot reads them."""
    from _ui_model import chat
    from agent_runner import slots, ui_model as U
    fake_run(tmp)
    one = {'question': 'Should agent-runner remove the dead forwards?', 'options': {'Yes, remove them (recommended)': [], 'No, leave them': []}}
    two = {'question': 'Should agent-runner close concept K54 as done?', 'options': {'Close it (recommended)': [], 'Keep it open': []}}
    w1 = write('/r/.runner/option-tasks/dead.json', one)['message']['content'][0]
    w2 = {**write('/r/.runner/option-tasks/k54.json', two)['message']['content'][0], 'id': 'tw2'}
    rows = [you('tidy up'), {'type': 'assistant', 'uuid': 'u1', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [w1, w2]}},
            done_tool(), say('Both are under Needs you.\n\nDECIDE: remove the forwards?\nDECIDE: close K54?', 'u1s')]
    path = chat(7, 'sid-7', rows)
    with mock.patch.object(slots, 'transcript', lambda sid: path), \
            mock.patch.object(slots, 'entries', lambda sid, skip_bad=False: list(rows)):
        got = U.chat_needs(U.control_rows({7: 'seven'}))
    eq([(r['chat'], r['id'], r['question']) for r in got], [('c7', 'u1', one['question']), ('c7', 'u1#2', two['question'])],
       'a card for each question, in order')


def test_ticked_concept_build_waits_b1150(tmp: Path) -> None:
    """B1150: c254's 'close K54?' card stays while K54 is ticked in DONE.md but its build F763 still waits on the pick.
    (B1129's check had no K54 in the plan, so all_gone never saw it ticked.)"""
    from _ui_model import chat
    from agent_runner import slots, state as S, ui_model as U
    repo = fake_run(tmp)
    (repo / 'plan' / 'DONE.md').write_text('# DONE\n- [x] **K54** Lab concept\n', encoding='utf-8')
    with open(repo / 'plan' / 'TODO.md', 'a', encoding='utf-8') as f:
        f.write("- [~] **F763** Build the option a person approves on concept K54's page: Lab\n")
    one = {'question': 'Should agent-runner remove the dead forwards?', 'options': {'Yes, remove them (recommended)': [], 'No, leave them': []}}
    two = {'question': 'Should agent-runner close the lab concept (K54) as done?', 'options': {'Close it (recommended)': [], 'Keep it open': []}}
    w1 = write('/r/.runner/option-tasks/dead-tailscale.json', one)['message']['content'][0]
    w2 = {**write('/r/.runner/option-tasks/k54-close.json', two)['message']['content'][0], 'id': 'tw2'}
    rows = [you('tidy up'), {'type': 'assistant', 'uuid': 'u1', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [w1, w2]}},
            done_tool(), say('Both are under Needs you.\n\nDECIDE: remove the forwards?\nDECIDE: close K54?', 'u1s')]
    path = chat(7, 'sid-7', rows)
    with mock.patch.object(slots, 'transcript', lambda sid: path), \
            mock.patch.object(slots, 'entries', lambda sid, skip_bad=False: list(rows)):
        got = U.chat_needs(U.control_rows({7: 'seven'}))
    eq([r['question'] for r in got], [one['question'], two['question']], 'both cards, K54 build still waits')
    from agent_runner import chat_settled
    (repo / 'plan' / 'TODO.md').write_text('# TODO\n', encoding='utf-8')
    with open(repo / 'plan' / 'DONE.md', 'a', encoding='utf-8') as f:
        f.write('- [x] **F763** built\n')
    eq(chat_settled.all_gone({'K54'}, S.C), True, 'settled once the build left too')


def test_plan_ask_bash_b1220(tmp: Path) -> None:
    """B1220: a control session that stores its question with `plan ask` (a Bash call, no Write) asks it, whatever
    words its reply ends on (iFizBox control 106 worded the DECIDE differently, with words after it, and nothing
    reached Needs you); asked again after a delete, the newest file asks."""
    fake_run(tmp)
    f = tmp / 'option-tasks' / 'disc.json'
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({'question': 'Which disc dump should the bench use?',
                             'options': {'Retail (recommended)': [['T', 'bench retail']], 'Demo': [['T', 'bench demo']]}}))
    run = {'type': 'assistant', 'uuid': 'b1', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 'tb', 'name': 'Bash', 'input': {'command': 'agent-runner plan ask "Which disc dump?" --option Retail T x'}}]}}
    res = {'type': 'user', 'timestamp': AT, 'message': {'role': 'user', 'content': [
        {'type': 'tool_result', 'tool_use_id': 'tb', 'content': f'stored 2 option tasks for 2 options: {f}'}]}}
    end = 'Stored.\n\nDECIDE: Retail or demo for the bench? [Retail / Demo]\n\nTell me which.'
    a = Q.ask([you('bench?'), run, res, say(end, uuid='u5')], bare=True)
    eq(a and (a['question'], [o['name'] for o in a['options']]),
       ('Which disc dump should the bench use?', ['Retail', 'Demo']), 'the stored question asks, as stored')
    eq(Q.ask([you('bench?'), run, res, say(end, uuid='u5'), you('Retail')]), None, 'answered: gone')


def test_bracket_answers_b1275(tmp: Path) -> None:
    """B1275: a stored question whose bracket has an answer with no tasks (No) keeps it as a button."""
    fake_run(tmp)
    data = {'question': 'Build the test pack? [Yes, build and test it (recommended) / No]',
            'options': {'Yes, build and test it': [['F', 'build']]}}
    a = Q.ask([you('x'), write('/r/.runner/option-tasks/c121.json', data), done_tool(), say('ok')], bare=True)
    eq(a and (a['question'], a['options']), ('Build the test pack?',
       [{'name': 'Yes, build and test it', 'rec': True}, {'name': 'No', 'rec': False}]), 'both answers, once each')
    data = {'question': 'Go? [A / B]', 'options': {'B': [], 'C (recommended)': []}}
    a = Q.ask([you('x'), write('/r/.runner/option-tasks/g.json', data), done_tool(), say('ok')], bare=True)
    eq([o['name'] for o in a['options']], ['A', 'B', 'C'], 'bracket order, then stored extras')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_options), in_tmp(test_whole_b840), in_tmp(test_none), in_tmp(test_subagent), in_tmp(test_live),
                             in_tmp(test_about), in_tmp(test_about_live), in_tmp(test_twice_in_one_entry_b1076), in_tmp(test_about_words), in_tmp(test_after_named_b891), in_tmp(test_option_tap_b925),
                             in_tmp(test_passed_by_b965), in_tmp(test_concept_page_b1010), in_tmp(test_several_files_b1076),
                             in_tmp(test_concept_other_question_b1030), in_tmp(test_option_file_b1061),
                             in_tmp(test_no_file_decide_lines_b1157), in_tmp(test_live_transcript_t78), in_tmp(test_two_at_once_b1129), in_tmp(test_ticked_concept_build_waits_b1150),
                             in_tmp(test_relative_concept_link_b1182), in_tmp(test_plan_ask_bash_b1220), in_tmp(test_bracket_answers_b1275)]))
