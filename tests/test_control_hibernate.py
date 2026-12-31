"""B1287: an idle chat's process stops after `[run] control_idle` (the chat stays listed and resumes on a message):
a talked chat follows control_idle, a chat last seen in a closed tab stops after FOCUS_GRACE, and a stuck turn
(person spoke last, or a tool turn) stops after STUCK_IDLE."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import eq, report  # noqa: E402

from agent_runner import control as K, control_focus as F, control_idle as I, state as S  # noqa: E402

H = 3600.0


class FakeC:
    def __init__(self, d: Path):
        self.d = d
        self.run = {'control_idle': '1h'}

    def notes(self, *parts):
        return self.d.joinpath(*parts)


def test_talked_follows_control_idle():
    d = Path(tempfile.mkdtemp(prefix='agent-runner-hib-'))
    with mock.patch.object(S, 'C', FakeC(d)), mock.patch.object(K, 'C', FakeC(d)):
        cf = K.control_cfg()
        eq(cf['talked'], 3600.0, 'talked tier follows control_idle = 1h')
        st = {'last': 'claude', 'text': 'Done.', 'at': 1000.0, 'running': set(), 'title': '', 'said': 5, 'queued': False}
        eq(K.control_verdict(st, cf, 1000.0 + 2 * H, 7)[0], 'close', 'a talked chat quiet 2 h closes under control_idle 1h')


def test_closed_tab_grace():
    d = Path(tempfile.mkdtemp(prefix='agent-runner-hib-'))
    with mock.patch.object(S, 'C', FakeC(d)):
        F.record('tabA', 'c4', True, now=1000.0)
        F.record('tabA', '', True, now=1010.0)  # the tab moved off the chat
        eq(F.on_page(4, 8 * H, 1000.0 + 10 * 60), True, 'seen 10 min ago: kept')
        eq(F.on_page(4, 8 * H, 1000.0 + 2 * H), False, 'seen 2 h ago: no longer pinned for the 8 h control_idle')


def test_stuck_turn_hibernates():
    cf = {'idle': H, 'quick': 1800.0, 'talked': H, 'open': []}
    d = Path(tempfile.mkdtemp(prefix='agent-runner-hib-'))
    with mock.patch.object(S, 'C', FakeC(d)):
        for last in ('person', 'tool'):
            st = {'last': last, 'text': '', 'at': 1000.0, 'running': set(), 'title': '', 'said': 2, 'queued': False}
            eq(K.control_verdict(st, cf, 1000.0 + H, 7)[0], 'keep', f'{last} last, 1 h: kept')
            eq(K.control_verdict(st, cf, 1000.0 + I.STUCK_IDLE + 1, 7)[0],
               'close', f'{last} last for over STUCK_IDLE: its process stops')


def test_waiting_chat_hibernates():
    """F921: a chat ending on a DECIDE or an open question keeps its process until control_idle, then it stops."""
    cf = {'idle': H, 'quick': 1800.0, 'talked': H, 'open': list(K.OPEN_PHRASES)}
    d = Path(tempfile.mkdtemp(prefix='agent-runner-hib-'))
    with mock.patch.object(S, 'C', FakeC(d)):
        for text in ('Done.\nDECIDE: Which look? [Full / Small]', 'Done. Should I also drop T9?'):
            st = {'last': 'claude', 'text': text, 'at': 1000.0, 'running': set(), 'title': '', 'said': 2, 'queued': False}
            eq(K.control_verdict(st, cf, 1000.0 + 600, 7)[0], 'keep', f'{text[-12:]!r}: kept 10 min')
            v = K.control_verdict(st, cf, 1000.0 + H + 1, 7)
            eq((v[0], I.WAITING in v[1]), ('close', True), f'{text[-12:]!r}: its process stops after control_idle')


def test_warm_cap_lru():
    eq(I.over_cap([(5.0, 3), (1.0, 7), (3.0, 2)], 8, cap=6), [7, 2], 'two over: the two least lately active stop')
    eq(I.over_cap([(5.0, 3)], 6, cap=6), [], 'at the cap: none stops')
    eq(I.over_cap([(5.0, 3)], 9, cap=6), [3], 'only chats that may stop are stopped')


def test_stop_files_question_first():
    d = Path(tempfile.mkdtemp(prefix='agent-runner-hib-'))
    pidf = d / 'control7.pid'
    st = {'last': 'claude', 'text': 'DECIDE: Which look? [Full / Small]', 'at': 1000.0, 'bridge': ''}
    with mock.patch.object(S, 'C', FakeC(d)), mock.patch.object(K, 'C', FakeC(d)), \
            mock.patch('agent_runner.plat.terminate') as term, mock.patch.object(K, 'log'), \
            mock.patch('agent_runner.control_harness.resume_hint', return_value='claude -r s1'):
        pidf.write_text('123 s1\n')
        with mock.patch.object(K, 'file_control_ask', return_value=''):
            eq(I.stop(7, 123, pidf, 's1', st, 'w', 2000.0), False, 'question not filed yet: the process is kept')
        eq((term.called, pidf.exists()), (False, True), 'and left running')
        with mock.patch.object(K, 'file_control_ask', return_value='Q5') as f:
            eq(I.stop(7, 123, pidf, 's1', st, 'w', 2000.0), True, 'question filed: the process stops')
        eq(f.call_args[0][2], 'Which look? [Full / Small]', 'the DECIDE question is what is filed')
        eq((term.called, pidf.exists(), (d / 'control7.closed').exists()), (True, False, True), 'stopped, marked idle-closed')


if __name__ == '__main__':
    report([test_talked_follows_control_idle, test_closed_tab_grace, test_stuck_turn_hibernates,
            test_waiting_chat_hibernates, test_warm_cap_lru, test_stop_files_question_first])
