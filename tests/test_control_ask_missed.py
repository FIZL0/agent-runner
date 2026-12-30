"""F880: a chat's question with no stored `plan ask` still gets a card; `plan ask --host` asks over ssh.

    python3 tests/test_control_ask_missed.py
"""
from __future__ import annotations

from _check import FAILED, check as _check


def check(what, ok, extra=''):
    _check(ok, what, extra)

from agent_runner import control_ask as A
from agent_runner.chat_question import file_asks


def turn(text: str) -> list:
    return [{'type': 'user', 'uuid': 'u1', 'message': {'role': 'user', 'content': 'go on'}},
            {'type': 'assistant', 'uuid': 'a1', 'message': {'role': 'assistant', 'model': 'm',
                                                            'content': [{'type': 'text', 'text': text}]}}]


def names(asks: list) -> list:
    return [o['name'].replace(' (recommended)', '') for a in asks for o in a['options']]


# a turn ending on an unstored DECIDE line with bracket options: its options are the buttons
got = file_asks(turn('Looked at agy.\n\nDECIDE: Should agy work on the sync bug first? [Sync first (recommended) / Docs first]'))
check('DECIDE with options: one card', len(got) == 1, got)
check('DECIDE with options: its buttons', names(got) == ['Sync first', 'Docs first'], got)

# an unstored DECIDE line with no bracket: Yes / No
got = file_asks(turn('Done.\n\nDECIDE: Should agy get the priority fix next'))
check('DECIDE without options: a card', len(got) == 1, got)
check('DECIDE without options: Yes / No', names(got) == ['Yes', 'No'], got)

# a turn that ends on a question with no DECIDE line
A.MISSED.clear()
got = file_asks(turn('The build passes now. Shall I release version 2.1 today?'))
check('plain question: a card', len(got) == 1 and 'release version 2.1' in got[0]['question'], got)
check('plain question: Yes / No', names(got) == ['Yes', 'No'], got)
check('the miss is noted once', len(A.MISSED) == 1, A.MISSED)
file_asks(turn('The build passes now. Shall I release version 2.1 today?'))
check('still once', len(A.MISSED) == 1, A.MISSED)

# a turn that asks nothing: no card
check('no question: no card', file_asks(turn('All done, the tests pass.')) == [])
check('missed_question: none', A.missed_question('Fine.') == '')

# plan ask --host: the question goes to that machine's runner over ssh
seen = []
rc = A.remote_ask(['Which first? [A / B]', '--option', 'A', 'F', 'do a', '--files', 'x', '--host', 'box',
                   '--project', '~/repos/agy'], run=lambda h, s: seen.append((h, s)) or 0)
check('--host: run on that host', rc == 0 and seen and seen[0][0] == 'box', seen)
check('--host: in its folder', seen and seen[0][1].startswith("cd ~/repos/agy && "), seen)
check('--host: plan ask there, without --host', seen and "plan ask 'Which first? [A / B]' --option A F 'do a'" in seen[0][1]
      and '--host' not in seen[0][1] and '--project' not in seen[0][1], seen)
check('--host with no folder known refuses', A.remote_ask(['q', '--host', 'nowhere-xyz'], run=lambda h, s: 0) == 2)

raise SystemExit(1 if FAILED else 0)
