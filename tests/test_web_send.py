"""B898: a new chat's first message that is in the new chat's transcript leaves the outbox, even when the run's
answer to the send was lost.

    python3 tests/test_web_send.py
"""
from __future__ import annotations

from _check import check, eq, report
from _web import logic_js
from agent_runner import web as W  # noqa: E402


def test_delivered() -> None:
    nc = {'cid': 'a1', 'name': 'new_control', 'args': {'wait': False}, 'newchat': True, 'state': 'sending', 'say': 'New chat'}
    to = {'cid': 'b2', 'name': 'chat_to', 'args': {'to': '@a1', 'text': 'start the run'}, 'state': 'sending'}
    other = {'cid': 'c3', 'name': 'chat_to', 'args': {'to': 'c4', 'text': 'hi'}, 'state': 'sending'}
    seen = [{'kind': 'you', 'text': 'start the run', 'at': 5}]
    r = logic_js([['obDelivered', [nc, to, other], seen],
                  ['obDelivered', [nc, to, other], [{'kind': 'you', 'text': 'something else', 'at': 5}]],
                  ['obDelivered', [{**nc, 'ask': 'start the run'}], seen],
                  ['obDelivered', [nc, to], seen, '@zz']])
    eq(r[3]['ph'], '', 'only the awaited new chat is matched')
    eq(r[0], {'box': [other], 'ph': '@a1'}, 'a delivered new-chat send and its waiting message leave the outbox')
    eq(r[1]['ph'], '', 'other words in the transcript leave it as it is')
    eq(r[2], {'box': [], 'ph': '@a1'}, "the new chat's own first message (ask) counts too")


def test_wired() -> None:
    page = W.page_html().decode()
    check('obSeen(n,f.entries);' in page, "loadFeed looks for a waiting new chat's words")
    check('loadFeed(nm)}  // B898' in page, 'takeSnap loads the fresh chats while the new chat waits')


if __name__ == '__main__':
    raise SystemExit(report([test_delivered, test_wired]))
