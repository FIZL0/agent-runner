"""B1233: a control chat whose sent message the agent CLI put back in its input (stopped before it answered) keeps the
chat view, and shows those words as a message not sent, instead of the whole terminal (prompt, status line, mode line)
(agent_runner/page/098-chatputback.logic.js, 090-chats.js feedSee).

    python3 tests/test_chat_putback.py        (needs node)
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from _web import logic_js

RULE = '─' * 87
# the screen of the reported chat (comeover c15, Claude Code 2.1), as the terminal holds it after 'done' came back
SCREEN = ['  Reply "done" once https://comeover.party opens the site. I\'ll then run the live check', '  and settle D3.', '',
          '✻ Churned for 11s · done 5:34 PM', '', RULE, '❯\u00a0done', RULE, '  [PONYTAIL]',
          '  ⏵⏵ bypass permissions on (shift+tab to cycle) · ← 2 agents']
FEED = [{'kind': 'say', 'text': 'Reply "done" once https://comeover.party opens the site.'}, {'kind': 'you', 'text': 'done'}]


def test_put_back_keeps_chat_view():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    foot = logic_js([['feedFoot', SCREEN]])[0]
    check(foot and foot['text'] == 'done' and foot['status'] == ['[PONYTAIL]'], 'the screen\'s prompt is found, with done in it', foot)
    typed = {**foot, 'text': 'something new'}
    r = logic_js([['feedAll', foot, FEED], ['feedAll', foot, FEED[:1]], ['feedAll', typed, FEED], ['feedAll', None, FEED],
                  ['feedAll', {**foot, 'text': ''}, FEED], ['feedPutBackHTML', foot, FEED], ['feedPutBackHTML', typed, FEED],
                  ['feedAll', {**foot, 'text': '  done '}, [{'kind': 'you', 'text': 'done\n'}]]])
    eq(r[0], False, 'a sent message put back in the input keeps the chat view (no whole terminal)')
    eq(r[1], True, 'words the chat never sent (typed into the session) show the whole terminal, as before')
    eq(r[2], True, 'other words than the sent message: the whole terminal')
    eq(r[3], True, 'no prompt found: the whole terminal')
    eq(r[4], False, 'an empty input: the chat view')
    check('putback' in r[5] and 'done' in r[5] and 'data-feedkey="enter"' in r[5] and 'Not sent' in r[5],
          'the put-back words show as a message not sent, with Send again (Enter)', r[5])
    eq(r[6], '', 'typed words get no such bubble')
    eq(r[7], False, 'spaces and line ends do not matter')


if __name__ == '__main__':
    raise SystemExit(report([test_put_back_keeps_chat_view]))
