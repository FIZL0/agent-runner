"""B1045: a chat open in a run page is never closed for idle time; an ended chat opened resumes without a click."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import control as K, control_focus as F, state as S  # noqa: E402


class FakeC:
    def __init__(self, d: Path):
        self.d = d

    def notes(self, *parts):
        return self.d.joinpath(*parts)


def test_open_chat_kept():
    d = Path(tempfile.mkdtemp(prefix='agent-runner-focus-'))
    st = {'last': 'claude', 'text': 'Done.', 'at': 1000.0, 'running': set(), 'title': '', 'said': 3, 'queued': True}
    cf = {'idle': 600, 'quick': 60, 'talked': 1800, 'open': []}
    with mock.patch.object(S, 'C', FakeC(d)):
        far = 1000.0 + 10 * 86400
        for one_ask in (False, True):
            for said in (1, 3):
                eq(K.control_verdict({**st, 'said': said}, cf, far, 7, one_ask)[0], 'close', f'idle, not on a page: closes ({said}, {one_ask})')
        F.record('tabA', 'c7', False, now=far - 10)  # open in a tab in the background
        for one_ask in (False, True):
            for said in (1, 3):
                eq(K.control_verdict({**st, 'said': said}, cf, far, 7, one_ask), ('keep', 'open on the run page'),
                   f'open in a page: kept past every idle tier ({said}, {one_ask})')
        eq(K.control_verdict(st, cf, far, 8)[0], 'close', 'another chat still closes')
        eq(K.control_verdict(st, cf, far + F.FOCUS_OPEN + 1, 7)[0], 'close', 'the page went away (no ping): closes')
        F.record('tabB', 'c9', True, now=far)  # focused, then the page moved to no chat
        F.record('tabB', '', True, now=far + 100)
        eq(K.control_verdict(st, cf, far + 300, 9)[0], 'keep', 'focused within control_idle: kept')
        eq(K.control_verdict(st, cf, far + 700, 9)[0], 'close', 'focused longer ago than control_idle: closes')
        eq(F.chat_focus('tabC', 'c3', True)['ok'], True, 'the page ping is taken')
        eq(F.chat_focus('a b', 'x', True)['ok'], False, 'a bad ping is refused')
        from agent_runner import ui_model as U
        check(U.ACTIONS.get('chat_focus') is F.chat_focus, 'chat_focus is an action the page can send')


def test_ended_chat_resumes():
    from _web import logic_js
    got = logic_js([
        ['chatAutoResume', 'c4', {'ok': False, 'resume': True}, []],
        ['chatAutoResume', 'c4', {'ok': False, 'resume': True}, ['c4']],
        ['chatAutoResume', 'c4', {'ok': False, 'resume': False, 'why': 'gone'}, []],
        ['chatAutoResume', 'c4', {'ok': True}, []],
        ['chatAutoResume', '@s1', {'ok': False, 'resume': True}, []],
        ['chatFocusOf', 'c4'], ['chatFocusOf', '@s1'],
    ])
    eq(got, [True, False, False, False, False, 'c4', ''], 'an ended chat opened resumes once, without a click; else the card')
    page = Path(__file__).resolve().parent.parent / 'agent_runner/page'
    js = ''.join(p.read_text(encoding='utf-8') for p in sorted(page.glob('090-chats*.js')))  # B1333: the ping lives in 090-chats_tail.js
    check('chatAutoResume(n,i,FD.tried)' in js and "name:'chat_focus'" in js, 'the chat view resumes and pings')


if __name__ == '__main__':
    report([test_open_chat_kept, test_ended_chat_resumes])
