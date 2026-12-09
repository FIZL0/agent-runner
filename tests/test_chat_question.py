"""F192a: the question a chat's last answer ends on, as /live says it for the question card.

    python3 tests/test_chat_question.py
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import fake_run, in_tmp
from agent_runner import chat_question as Q, session_now as N, web as W

ASK = 'Two ways to draw it.\n\nDECIDE: Which look? [Small / Full (recommended) / No change]'
AT = '2026-11-24T10:00:00.000Z'
LINK = 'https://omarchy-desktop.example.ts.net:8771/p/iFizBox/concept/F440b'
LONG_Q = ('Should I attach both showcase videos to iFizBox\'s "Watch the new showcase video" item in Needs you, so they play there '
          "(on an iPhone too, though that is untested)? This changes only that item's attachments in the iFizBox project.")
LONG = f'Both are ready.\n\nDECIDE: {LONG_Q} [Attach both videos (recommended) / Leave the item as it is] {LINK}'  # B840
SHOWN = [{'name': 'Full', 'rec': True}, {'name': 'Small', 'rec': False}, {'name': 'No change', 'rec': False}]


def you(text: str) -> dict:
    return {'type': 'user', 'timestamp': AT, 'message': {'role': 'user', 'content': text}}


def say(text: str, uuid: str = 'u1', **more) -> dict:
    return {'type': 'assistant', 'uuid': uuid, 'timestamp': AT,
            'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}]}, **more}


def tool() -> dict:
    return {'type': 'assistant', 'uuid': 'u2', 'timestamp': AT, 'message': {'role': 'assistant', 'content': [
        {'type': 'tool_use', 'id': 't1', 'name': 'Bash', 'input': {'command': 'ls'}}]}}


def test_options(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask([you('hi'), say(ASK)]), {'id': 'u1', 'question': 'Which look?', 'options': SHOWN},
       'the question, and its options with the recommended one first and marked')
    eq([o['name'] for o in Q.ask([say('**DECIDE: Go on? [Yes / No]**')])['options']], ['Yes', 'No'], 'none recommended: as written')
    eq(Q.ask([say('DECIDE: Which? [A / B] https://claude.ai/x')]),
       {'id': 'u1', 'question': 'Which?', 'options': [{'name': 'A', 'rec': False}, {'name': 'B', 'rec': False}], 'page': 'https://claude.ai/x'},
       'a link after the bracket is not in the question: it is the page (F582)')
    think = {'type': 'assistant', 'uuid': 'u4', 'message': {'content': [{'type': 'thinking', 'thinking': 'hm'}]}}
    watch = {'type': 'assistant', 'uuid': 'u5', 'message': {'content': [
        {'type': 'tool_use', 'id': 't2', 'name': 'Monitor', 'input': {'command': './run since --follow --needs-you'}}]}}
    eq(Q.ask([say(ASK), think, watch])['id'], 'u1', 'thinking, or the standing watch set again, after it: the same question')
    a, b = Q.ask_of(ASK), Q.ask_of(ASK.replace('Which look?', 'Which size?'))
    eq((a['id'] == Q.ask_of(ASK)['id'], a['id'] == b['id']), (True, False), 'with no uuid the id is the question\'s own')


def test_whole_b840(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask_of(LONG, 'u1'), {'id': 'u1', 'question': LONG_Q, 'options': [
        {'name': 'Attach both videos', 'rec': True}, {'name': 'Leave the item as it is', 'rec': False}], 'page': LINK}, 'the whole question')
    plain = ('word ' * 100).strip() + '?'
    eq(Q.decide_question(f'DECIDE: {plain}'), plain, 'over 240, with no bracket')
    old = Q.cut_question(Q.decide_question(LONG))
    check('…' in old and len(old) <= 240, 'as it was cut before', old)
    eq(Q.ask_of(LONG)['id'], Q.ask_of(f'DECIDE: {old}')['id'], 'with no uuid, it has the id it had then')


def test_none(tmp: Path) -> None:
    fake_run(tmp)
    for why, rows in (
            ('nothing said', []),
            ('no DECIDE line', [say('Which look? [Small / Full]')]),
            ('the DECIDE is not the last line', [say('DECIDE: Which? [A / B]\nI wait.')]),
            ('no options', [say('DECIDE: What should it be called?')]),
            ('one option', [say('DECIDE: Go? [Yes]')]),
            ('two recommended', [say('DECIDE: Which? [A (recommended) / B (recommended)]')]),
            ('a bracket after a link', [say('DECIDE: Which? https://claude.ai/x [A / B]')]),
            ('the person has spoken since', [say(ASK), you('Full')]),
            ('the turn goes on', [say(ASK), tool()]),
            ('it goes on in the same entry', [{**say(ASK), 'message': {'content': say(ASK)['message']['content']
                                                                      + tool()['message']['content']}}]),
            ('a later answer ends on something else', [say(ASK), you('Full'), say('Done.', 'u3')])):
        eq(Q.ask(rows), None, why)


def test_subagent(tmp: Path) -> None:
    fake_run(tmp)
    eq(Q.ask([say(ASK), say('Looked.', 'side', isSidechain=True)])['id'], 'u1', "a subagent's words are not the chat's")


def test_live(tmp: Path) -> None:
    """/live carries it, read again as the transcript grows."""
    fake_run(tmp)
    f = tmp / 't.jsonl'

    def add(d: dict) -> None:
        with open(f, 'a', encoding='utf-8') as o:
            o.write(json.dumps(d) + '\n')
    add(say(ASK))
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
    g.write_text(json.dumps(say(ASK)) + '\n', encoding='utf-8')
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
    q, why = say(ASK), you(ABOUT + 'why?')
    stop = you('[Request interrupted by user]')
    for what, rows in (
            ('the message', [q, why]),
            ('the reply under way', [q, why, tool()]),
            ('the reply', [q, why, tool(), say('Because.', 'u3')]),
            ('more of them', [q, why, say('Because.', 'u3'), you(ABOUT + 'and?'), say('So.', 'u4')]),
            ('typed in as a paste', [q, you(f'\n\n<pasted_content id="1a2b">\n{ABOUT}why?\n</pasted_content id="1a2b">\n')]),
            ('typed during the reply', [q, why, tool(), queued(ABOUT + 'and?'), say('So.', 'u4')]),
            ('a reply that was stopped', [q, why, tool(), stop]),
            ('a slash command', [q, why, say('Because.', 'u3'), you('<command-name>/compact</command-name>')])):
        eq((Q.ask(rows) or {}).get('id'), 'u1', f'still asked after {what}')
    for what, rows in (
            ('an answer in other words', [q, why, say('Because.', 'u3'), you('blue')]),
            ('one typed during the reply', [q, why, tool(), queued('blue'), say('Blue then.', 'u3')]),
            ('an answer, then words about it', [q, you('Full'), say('Done.', 'u3'), why, say('Because.', 'u4')]),
            ('a paste beside other words', [q, you(f'blue\n<pasted_content id="1">\n{ABOUT}why?\n</pasted_content id="1">\n')]),
            ('the words later in a message', [q, you('I wrote: ' + ABOUT + 'why?')]),
            ('only the first half of them', [q, you('About your question “Which look?”: Full')]),
            ('a question with no options', [q, why, say('DECIDE: What should it be called?', 'u3')])):
        eq(Q.ask(rows), None, f'no longer asked after {what}')
    later = say('DECIDE: Which size? [Big / Little]', 'u5')
    eq(Q.ask([q, why, later])['id'], 'u5', 'another question takes its place')
    eq(Q.ask([q, why, later, you(ABOUT + 'and?'), say('So.', 'u6')])['id'], 'u5', 'and stays in it')


def test_about_live(tmp: Path) -> None:
    """F430: /live says it as the messages go in; a read of the file anew (a reload, another device) says the same."""
    fake_run(tmp)
    f = tmp / 't.jsonl'

    def add(*rows: dict) -> None:
        with open(f, 'a', encoding='utf-8') as o:
            o.writelines(json.dumps(d) + '\n' for d in rows)

    def op(what: str, text: str = '') -> dict:
        return {'type': 'queue-operation', 'operation': what, 'timestamp': AT, **({'content': text} if text else {})}

    def asked() -> tuple:
        N._TASKS.clear()
        d = N.live('c2')
        return (d['ask'] or {}).get('id'), d['queued']
    with mock.patch.object(N, 'transcript', lambda n, r: str(f)):
        with mock.patch.object(N, 'record', lambda n: {'status': 'busy'}):
            add(say(ASK), you(ABOUT + 'why?'), tool(), op('enqueue', ABOUT + 'and?'))
            eq(asked(), ('u1', 1), 'words about it that are queued leave it open')
            add(op('enqueue', 'blue'))
            eq(asked(), (None, 2), 'an answer queued after them does not')
            add(op('remove', 'blue'), op('dequeue'))
            eq(asked(), ('u1', 0), 'the queue is empty: still asked')
        with mock.patch.object(N, 'record', lambda n: {'status': 'busy', 'harness': True, 'queued': 1}):
            eq(asked(), (None, 1), 'the harness loop does not say what is queued: taken as an answer')
        with mock.patch.object(N, 'record', lambda n: {'status': 'idle'}):
            add(say('Because.', 'u3'))
            eq(asked(), ('u1', 0), 'the reply leaves it open')
            add(you('blue'), say('Blue then.', 'u4'))
            eq(asked(), (None, 0), 'answered in the terminal')


def test_about_words(tmp: Path) -> None:
    fake_run(tmp)
    js = (W.PAGE_DIR / '024-questionchat.logic.js').read_text(encoding='utf-8')
    check(f"QUESTION_ABOUT='{Q.ABOUT}', QUESTION_NOT='{Q.NOT}'" in js, 'the page words it as /live reads it')


SETUP_Q = ("Should agent-runner's setup agent chat (finding the test command and preparing task worktrees) also open as a chat on "
           'the run page, not only in the terminal that ran setup?')
SETUP = f'The setup chat still runs only in the terminal.\n\nSay "do F532 here" to start it now.\n\nDECIDE: {SETUP_Q} [Yes, on the run page too / No, terminal only]'


def test_after_named_b891(tmp: Path) -> None:
    fake_run(tmp)
    rows = [say('DECIDE: Should first run ask for the test command? [Yes / No]', 'u1'),
            you(Q.answered_with('Should first run ask for the test command?', 'Yes')), say(SETUP, 'u2')]
    eq([(a['id'], a['question'], [o['name'] for o in a['options']]) for a in Q.open_asks(rows)],
       [('u2', SETUP_Q, ['Yes, on the run page too', 'No, terminal only'])], 'an earlier named answer closes no later question')
    eq(Q.open_asks([*rows, you(Q.answered_with(SETUP_Q, 'Yes'))]), [], 'its own named answer closes it')


def test_option_tap_b925(tmp: Path) -> None:
    """A tap that queues an option's stored tasks answers the chat's question: it leaves /live and Needs you."""
    from agent_runner import option_tasks as O, ui_model as UC
    fake_run(tmp)
    f = tmp / 't.jsonl'
    f.write_text(json.dumps(say(ASK)) + '\n', encoding='utf-8')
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


ASK_B = 'Here is the background.\n\nDECIDE: Which court? [Clay (recommended) / Grass]'


def test_passed_by_b965(tmp: Path) -> None:
    """A DECIDE the person passes by with a new topic stays open: filed with the next one; picking its option settles it."""
    from agent_runner import control_settled as Z
    fake_run(tmp)
    rows = [you('hi'), say(ASK, 'u1'), you('add a 3D court background'), say(ASK_B, 'u3')]
    eq(Q.ask(rows)['id'], 'u3', 'the last question is the open one')
    eq([a['id'] for a in Q.passed_by(rows)], ['u1'], 'the first is passed by, still open')
    with mock.patch.object(Q, 'needs', lambda sid: {}):
        have, asks = Z.to_file(rows, 's1', 'Which court? [Clay (recommended) / Grass]')
    eq(have, [], 'none filed yet')
    eq([(a['id'], x) for a, x in asks], [('u1', 'Which look? [Full (recommended) / Small / No change]'),
                                         ('u3', 'Which court? [Clay (recommended) / Grass]')], 'both are filed')
    eq([a['id'] for a in Q.passed_by(rows + [you('Full, please'), say('ok')])], ['u3'],
       'a later pick of its option settles it (the court one it passed by stays)')
    eq(Q.passed_by([you('hi'), say(ASK), you('Small'), say(ASK_B)]), [], 'an answer is no pass-by')
    check(Q.passed_by([you('hi'), say(ASK), you('yes, go')]) != [], 'F676: a yes in words is no answer: it stays waiting')


def test_concept_page_b1010(tmp: Path) -> None:
    """A DECIDE naming a K item filed with only a claude.ai page (no local copy) and no link: its card has that page."""
    from agent_runner import state as S
    fake_run(tmp)
    S.C.done.write_text('# DONE\n\n- [x] **K23** concept: court looks; concept page: https://claude.ai/public/artifacts/abc\n',
                          encoding='utf-8')
    a = Q.ask([say('DECIDE: Which court look for K23? [Clay (recommended) / Grass]')])
    eq((a.get('page'), a.get('concept')), ('https://claude.ai/public/artifacts/abc', 'K23'), 'the filed page, linked')
    eq('page' in Q.ask([say('DECIDE: Which court look for K99? [Clay / Grass]')]), False, 'an unknown K item: no page')


WIN = 'Two places.\n\nDECIDE: Where should the Windows install checks run? [On this desktop (recommended) / Skip them]'
WAIT = 'It is slow.\n\nDECIDE: Should the release wait for the long build? [Keep waiting (recommended) / Release now]'


def test_answered_in_words_b1019(tmp: Path) -> None:
    """F676 (was B1019): a DECIDE the person answers in words (no option tapped, no answer passed) stays waiting."""
    from agent_runner import control_settled as Z
    fake_run(tmp)
    rows = [you('hi'), say(WIN, 'u1'), you('check them on the work windows machine'), say('Noted on the item.', 'u3')]
    eq(Q.ask(rows), None, 'no card')
    eq([a['id'] for a in Q.passed_by(rows)], ['u1'], 'answered in words: still waiting')
    with mock.patch.object(Q, 'needs', lambda sid: {}):
        check(Z.to_file(rows, 's1', '')[1] != [], 'filed under Needs you')
    eq([a['id'] for a in Q.passed_by([you('hi'), say(WIN, 'u1'), you('add a 3D court background'), say('ok', 'u3')])], ['u1'],
       'a new topic still passes it by')
    about = f'About your question “{Q.ask([say(WAIT)])["question"]}” (not my answer): '
    rows = [you('hi'), say(WAIT, 'u1'), you(about + 'Keep waiting'), say('Shelved the release.', 'u3')]
    eq(Q.ask(rows), None, 'an answer typed as About your question closes the card')
    with mock.patch.object(Q, 'needs', lambda sid: {}):
        eq(Z.to_file(rows, 's1', '')[1], [], 'and files nothing')
    eq(Q.ask([you('hi'), say(WAIT, 'u1'), you(about + 'why wait?'), say('Because.', 'u3')])['id'], 'u1',
       'a question about it keeps it open')
    named = [you('hi'), say(WIN, 'u1'), you(Q.answered_with(Q.ask([say(WIN)])['question'], 'the work laptop')), say('ok', 'u3')]
    eq((Q.ask(named), Q.passed_by(named)), (None, []), 'an answer via My answer to your question closes it too')

def test_concept_other_question_b1030(tmp: Path) -> None:
    """A DECIDE naming a filed concept but asking a question of its own stays a card; one restating the pick folds."""
    from agent_runner import option_tasks as O
    fake_run(tmp)
    k45 = {'concept': 'K45', 'build': 'F9', 'title': 'all-projects page', 'waits': True, 'answer': '', 'text': ''}
    other = Q.ask([say('DECIDE: Which extras should the all-projects page rework (concept K45, option A) include? '
                       '[A with all 8 extras / A with quick answer, stuck runs, usage, pin and hide / Plain A only]')], bare=True)
    pick = Q.ask([say('DECIDE: Which option for K45? [A (recommended) / Option B / C]')], bare=True)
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


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_options), in_tmp(test_whole_b840), in_tmp(test_none), in_tmp(test_subagent), in_tmp(test_live),
                             in_tmp(test_about), in_tmp(test_about_live), in_tmp(test_about_words), in_tmp(test_after_named_b891), in_tmp(test_option_tap_b925),
                             in_tmp(test_passed_by_b965), in_tmp(test_concept_page_b1010), in_tmp(test_answered_in_words_b1019),
                             in_tmp(test_concept_other_question_b1030), in_tmp(test_option_file_b1061)]))
