"""The run page, Chats list drafts (F607): a new chat with no message yet shows as a Draft row with its model.

    python3 tests/test_web_chat_drafts.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W  # noqa: E402
from _web import logic_js  # noqa: E402


def test_chat_drafts_f607(_tmp=None):
    page = W.page_html().decode()
    check('data-draft="${esc(x.name)}"' in page and 'chatDraftRows(S.drafts)' in page, 'F607: the Chats list draws the Draft rows')
    check("chatDraftAdd(S.drafts,Date.now(),S.snap.chat_model)" in page, 'F607: + Chat makes a new draft every time')
    check("if(ctx&&ctx.kind==='chat')chatDraftsSet(chatDraftDrop(S.drafts,to))" in page, 'F607: the first message ends the draft')
    check("store.set(DRAFTS_KEY," in page and "JSON.parse(store.get(DRAFTS_KEY)" in page, 'F607: drafts are kept over a reload')
    if not shutil.which('node'):
        print('  (no node here: the draft list is skipped)')
        return
    a, = logic_js([['chatDraftAdd', [], 100, 'opus']])
    b, = logic_js([['chatDraftAdd', a['drafts'], 100, '']])
    eq(len(b['drafts']), 2, 'F607: a second + makes a second draft')
    check(a['draft']['id'] != b['draft']['id'], 'F607: each draft has its own id, even in the same millisecond')
    b['drafts'][1]['at'] = 200
    rows, left, after = logic_js([['chatDraftRows', b['drafts']], ['chatDraftDrop', b['drafts'], '+chat:' + a['draft']['id']],
                                  ['chatDraftRows', []]])
    eq([r['sub'] for r in rows], ['Draft', 'Draft · opus'], 'F607: newest first, marked Draft with its model')
    eq(rows[1]['name'], '+chat:' + a['draft']['id'], 'F607: a row opens its new chat view')
    eq([d['id'] for d in left], [b['draft']['id']], 'F607: sending a first message drops only that draft')
    eq(after, [], 'F607: no drafts, no rows')


if __name__ == '__main__':
    raise SystemExit(report([test_chat_drafts_f607]))
