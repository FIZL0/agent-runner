"""F535: a tap on an option with stored tasks queues them with no message to the session; the session hears the
answer ('Answered "<question>": <option>, queued F…') on its next message.

    python3 tests/test_option_answer_note.py
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from _check import check, eq, report
from _web import fake_repo, get, post, in_tmp  # noqa: E402

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import ui_model_actions as UA  # noqa: E402
from agent_runner import web as W  # noqa: E402

UC = U  # ui_model_chat runs in ui_model's namespace


def test_tap_queues_and_notes_f535(tmp: Path) -> None:
    from agent_runner import option_tasks, session_now
    from agent_runner import plan as P
    fake_repo(tmp)
    q = 'Should the demo app keep its old login page?'
    option_tasks.store(q, {'Yes': [['F', 'keep the login page'], ['T', 'test the login page']], 'No': []}, 'q1')
    ask = {'id': 'x1', 'question': q, 'options': [{'name': 'Yes', 'rec': True}, {'name': 'No', 'rec': False}]}
    added, sent = [], []

    def fake_add(a):
        added.append(a)
        print(f'added F{900 + len(added)}')
        return 0

    def no_send(*a, **k):
        raise AssertionError(f'a tap reached the session: {a!r}')
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1', snap=lambda: {})
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        with mock.patch.object(session_now, 'live', lambda n: {'ok': True, 'ask': ask, 'asks': [ask]}), \
                mock.patch.object(P, 'main', fake_add), mock.patch.object(UA, 'SEND', [no_send]), \
                mock.patch.object(UC, 'send', no_send):
            code, one = post(f'{base}/queue?t={token}', {'chat': 'c3', 'question': q + ' [Yes / No]', 'option': 'Yes'})
    finally:
        srv.stop()
    eq((code, one['ok'], one['queued']), (200, True, 2), 'the tap queues both tasks')
    eq([a[2] for a in added], ['keep the login page', 'test the login page'], 'by plan add')
    with mock.patch.object(UC, '_wake_closed', lambda *a: None), mock.patch.object(UC, '_starting', lambda *a: None), \
            mock.patch.object(UC, 'send', lambda n, t: sent.append((n, t)) or {'ok': len(sent) > 1, 'code': 0, 'out': ''}):
        UC.chat_to('lost', to='c3')
        UC.chat_to('go on', to='c3')
        UC.chat_to('and more', to='c3')
    sent = sent[2:]  # the first send of the answer failed, so it was kept for the next message
    eq(sent[0], ('c3', f'(Background, no reply or action needed: the person tapped "Yes" for "{q}", queued F901, F902. Do not act on this note; answer the message that follows.)'), 'bug1: the answer goes as its own turn')
    eq(sent[1], ('c3', 'go on'), 'bug1: the typed words go as they are, not glued onto the answer')
    eq(sent[2], ('c3', 'and more'), 'once only')
    eq(len(sent), 3, 'no other turn')

if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_tap_queues_and_notes_f535)]))
