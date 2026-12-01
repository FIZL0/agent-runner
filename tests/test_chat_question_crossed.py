"""B953: a person's message sent seconds after a chat's DECIDE question, before they could read it, crosses it: the
question stays open (its card on the run page, its row under Needs you, and the run files it), across every refresh.

    python3 tests/test_chat_question_crossed.py
"""
from __future__ import annotations

from pathlib import Path

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import fake_run, in_tmp
from agent_runner import chat_question as Q

ASK = 'Here is why.\n\nDECIDE: Should those stop showing? [Yes: hide them (recommended) / No: keep them all]'


def you(text: str, at: str) -> dict:
    return {'type': 'user', 'timestamp': f'2026-12-01T06:59:{at}Z', 'message': {'role': 'user', 'content': text}}


def say(text: str, at: str, uuid: str = 'u1') -> dict:
    return {'type': 'assistant', 'uuid': uuid, 'timestamp': f'2026-12-01T06:59:{at}Z',
            'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}]}}


def test_crossed(tmp: Path) -> None:
    fake_run(tmp)
    rows = [you('why so many?', '00.000'), say(ASK, '19.500')]
    eq(Q.ask(rows)['question'], 'Should those stop showing?', 'asked')
    rows.append(you('also these seem odd', '21.576'))  # 2 s later: written before the question came
    check(Q.ask(rows) is not None, 'a message 2 s after the question leaves it open')
    rows.append(you('and one more thing', '23.000'))
    check(Q.ask(rows) is not None, 'a second quick message leaves it open too')
    rows.append(say('Looking at those.', '30.000', 'u2'))  # each refresh reads the transcript as it grows
    eq((Q.ask(rows) or {}).get('id'), 'u1', 'still open after the reply to the other message')
    eq([a['id'] for a in Q.open_asks(rows)], ['u1'], '/live still has it for the card')
    rows.append(you('thanks', '50.000'))
    check(Q.ask(rows) is None, 'a later message closes it as before')


def test_answers(tmp: Path) -> None:
    fake_run(tmp)
    for words in ('Yes: hide them', 'yes', 'No: keep them all'):
        check(Q.ask([say(ASK, '19.500'), you(words, '21.000')]) is None, f'a quick tap answers: {words}')
    check(Q.ask([say(ASK, '19.500'), you('something else', '40.000')]) is None, 'a message well after answers it')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_crossed), in_tmp(test_answers)]))
