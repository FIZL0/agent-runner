"""B958: a chat's DECIDE leaves Needs you when its item is settled, and `plan confirm cN` settles it."""

import sys
import tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import chat_question, chat_settled, control_settled, state  # noqa: E402

fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


d = Path(tempfile.mkdtemp())
c = SimpleNamespace(notes=lambda *p: d.joinpath(*p) if p else d)
state.C = c
(d / 'control11.pid').write_text('1 s', encoding='utf-8')  # a control session is up
q = {'id': 'u1', 'question': 'Which option of concept K12 do we build? https://x/concept/K12', 'options': []}
rows = [{'name': 'c11', 'sid': 's', 'question': q, 'title': 'talk', 'at': time.time() - 60}]
chat_question.needs = lambda sid: {}
chat_question.tapped = lambda qq: False
chat_question.settled_elsewhere = lambda qq: False

check(len(chat_question.chat_needs(rows)) == 1, 'the DECIDE is listed before anything is settled')

# approving K12 (through `noting`, as `plan approve` runs) settles the build task and the concept
a = SimpleNamespace(cmd='approve', id='F40', rest=[])
import agent_runner.plan as P  # noqa: E402
P._ask = lambda tid, todo: ('CONCEPT', 'F40', 'K12', '', '', '', False)
control_settled.noting(c, a, None, lambda: 0)
check('K12' in chat_settled.settled_ids(c) and 'F40' in chat_settled.settled_ids(c), 'approve keeps both ids settled')
check(chat_question.chat_needs(rows) == [], 'approving K12 clears the chat DECIDE that names it')

# a question asked after the settling stays
rows2 = [{'name': 'c12', 'sid': 's', 'question': {**q, 'id': 'u2'}, 'title': 't', 'at': time.time() + 60}]
check(len(chat_question.chat_needs(rows2)) == 1, 'a DECIDE asked after the settling stays')

# a link-only mention counts
check(chat_settled.named('see https://h/concept/K7 page') == {'K7'}, 'a concept page link names its id')

# plan confirm cN settles that chat's listed DECIDE
q3 = {'id': 'u3', 'question': 'Ship it now? [Yes / No]', 'options': []}
rows3 = [{'name': 'c13', 'sid': 's', 'question': q3, 'title': 't', 'at': time.time()}]
chat_question.live_needs = lambda: chat_question.chat_needs(rows3)
ran = []
rc = control_settled.noting(c, SimpleNamespace(cmd='confirm', id='c13', rest=[]), None, lambda: ran.append(1) or 1)
check(rc == 0 and not ran, 'confirm c13 is handled without the task command')
check(chat_question.chat_needs(rows3) == [], 'confirm c13 drops its DECIDE from Needs you')

# its words go to the chat as the answer; shelve drops too
rows4 = [{'chat': 'c14', 'id': 'u4', 'question': 'Ship it now?'}]
got = []
out = chat_settled.answer_chat('confirm', 'c14', rows4, said='yes', send=lambda t, to: got.append((t, to)) or {'ok': True})
check(got and got[0][1] == 'c14' and got[0][0].endswith('yes') and 'Ship it now?' in got[0][0], 'confirm sends the answer')
check('sent' in out, 'and says so')
check('shelved' in chat_settled.answer_chat('shelve', 'c15', [{'chat': 'c15', 'id': 'u5', 'question': 'x'}]),
      'shelve c15 settles its DECIDE')

# change and shelve settle the named item too; a row with no time is never hidden
control_settled.noting(c, SimpleNamespace(cmd='shelve', id='F50', rest=[]), None, lambda: 0)
check(chat_settled.settled_question('Build F50 now?', time.time() - 5, c), 'shelving F50 settles a DECIDE naming it')
check(not chat_settled.settled_question('Build F50 now?', 0, c), 'with no time, not hidden')
check(chat_settled.answer_chat('confirm', 'c99', []) is None, 'a chat with nothing listed falls through')
check(chat_settled.answer_chat('confirm', 'F1', []) is None, 'a task id is no chat')

# B1026: an item that leaves the plan with no plan command (it landed, ticked or moved to DONE) settles its DECIDE
pd = Path(tempfile.mkdtemp())
(pd / 'TODO.md').write_text('- [x] **F60** landed\n- [ ] **F61** open\n', encoding='utf-8')
(pd / 'DONE.md').write_text('- [x] **F62** archived\n', encoding='utf-8')
c.todo, c.done = pd / 'TODO.md', pd / 'DONE.md'
t0 = time.time() - 5
check(chat_settled.settled_question('Build F60 now?', t0, c), 'a DECIDE naming a ticked item is settled')
check(chat_settled.settled_question('F60 or F62?', t0, c), 'every named item gone: settled')
check(not chat_settled.settled_question('F60 or F61?', t0, c), 'one named item still open: stays')
check(not chat_settled.settled_question('Use H264 for F60?', t0, c), 'a name the plan never had keeps it')

# B1085: a concept the chat confirmed (approved, or its build task queued) drops the chat's question card,
# whose options say 'Go with A' and which names the concept only by its title
(pd / 'TODO.md').write_text("- [ ] **F142** Build the option a person approves on concept K90's page: Challenge mode keeps "
                            "full difficulty — approved (c167): B\n", encoding='utf-8')
q5 = {'id': 'u5', 'question': 'Challenge mode keeps full difficulty: how should a player choose to keep a lost match?',
      'options': [{'name': 'Go with A', 'rec': True}, {'name': 'Go with B'}]}
rows5 = [{'name': 'c167', 'sid': 's', 'question': q5, 'title': 't', 'at': time.time() - 60}]
import agent_runner.plan as P2  # noqa: E402
_ens = P2.ensure
P2.ensure = lambda todo=None, done=None: (pd / 'TODO.md', pd / 'DONE.md')
check(chat_question.chat_needs(rows5) == [], 'a confirmed concept drops the chat question card')
(pd / 'TODO.md').write_text("- [~] **F142** Build the option a person approves on concept K90's page: Challenge mode keeps "
                            "full difficulty\n", encoding='utf-8')
check(len(chat_question.chat_needs(rows5)) == 1, 'an unanswered concept keeps it (its own item asks it)')
P2.ensure = _ens

# F779 (issue #11): the chat filed concept K8 itself and asks 'which concept?' by none of its id, link or title
P2.ensure = lambda todo=None, done=None: (pd / 'TODO.md', pd / 'DONE.md')
(pd / 'TODO.md').write_text("- [~] **F38** Build the option a person approves on concept K8's page: Bracket view\n",
                            encoding='utf-8')
(d / 'settled').mkdir(exist_ok=True)
control_settled.filed(c, ['K8', 'F38'], {'sid': 's8', 'n': 11})
q8 = {'id': 'u8', 'question': 'For the opentennis tournament bracket page, which concept should be built?',
      'options': [{'name': 'A: night centre court, cup in the middle (recommended)'}, {'name': 'B: day'}, {'name': 'C: clay'}]}
rows8 = [{'name': 'c11', 'sid': 's8', 'question': q8, 'title': 't', 'at': time.time() - 60}]
check(len(chat_question.chat_needs(rows8)) == 1, "the chat's own concept pick stays while its concept waits")
other = [{**rows8[0], 'sid': 'zz'}]
(pd / 'TODO.md').write_text("- [ ] **F38** Build the option a person approves on concept K8's page: Bracket view "
                            "— approved (web): A · Centre court at night\n", encoding='utf-8')
check(chat_question.chat_needs(rows8) == [], "approving the concept the chat filed drops the chat's DECIDE")
check(len(chat_question.chat_needs(other)) == 1, 'a chat that filed no concept keeps its question')
own = [{**rows8[0], 'question': {**q8, 'options': [{'name': 'A with all 8 extras'}, {'name': 'B'}]}}]
check(len(chat_question.chat_needs(own)) == 1, 'options of its own keep the card')
# shelving or changing it settles its ids (as `plan shelve` does through `noting`): that settles the question too
(pd / 'TODO.md').write_text("- [~] **F38** Build the option a person approves on concept K8's page: Bracket view\n",
                            encoding='utf-8')
chat_settled.settle(c, ['K8', 'F38'])
check(chat_question.chat_needs(rows8) == [], "shelving the concept the chat filed drops the chat's DECIDE")
check(chat_settled.named('[K8] which option should be built?') == {'K8'}, 'a DECIDE[K8] question names its item')
P2.ensure = _ens

# F758: a DECIDE settled elsewhere is a closed card: its question, its options, when; one still open is no card
ask = {'id': 'u9', 'question': 'Which option of concept K12 do we build?', 'options': [{'name': 'A'}, {'name': 'B'}]}
card = chat_settled.closed_card(ask, time.time() - 60)
check(bool(card) and card['id'] == 'u9' and card['at'] > 0 and len(card['options']) == 2, 'a settled DECIDE gives a closed card')
check(chat_settled.closed_card({**ask, 'question': 'Ship X99 now?'}, time.time() - 60) is None, 'an open DECIDE gives no closed card')
check(chat_settled.closed_card(None) is None, 'no question, no card')

sys.exit(1 if fails else 0)
