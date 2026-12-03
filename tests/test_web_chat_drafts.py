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
    check('data-draft="${esc(n)}"' in page and 'chatDraftRows(S.drafts)' in page, 'F607: the Chats list draws the Draft rows')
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
    kept, none = logic_js([['chatDraftKeep', b['drafts'], '+chat:' + a['draft']['id']], ['chatDraftKeep', b['drafts'], 'main']])
    eq([d['id'] for d in kept], [a['draft']['id']], 'F617: leaving a draft drops it, the open one stays')
    eq(none, [], 'F617: another chat or a reload leaves no empty draft')


def test_chat_drafts_f617(_tmp=None):
    page = W.page_html().decode()
    check('chatDraftsLeave();  // F617 (a test' in page and "chatDraftsSet(chatDraftKeep(S.drafts,'',chatDraftText))" in page,
          'F617: an empty draft goes when the reader leaves it, and over a reload')
    check("chatDraftRows(S.drafts).map(draftRow)" in page and 'data-draftdel="${esc(n)}"' in page and 'data-rowmenu="${esc(n)}"' in page,
          'F617: each Draft row has the trash Delete, and the three dots on touch')
    check("if(x=q('[data-draftdel]')){chatDraftsSet(chatDraftDrop(S.drafts,x.dataset.draftdel))" in page,
          'F617: Delete drops only the draft, with no server call')
    check("if(ctx&&ctx.kind==='chat')chatDraftsSet(chatDraftDrop(S.drafts,to))" in page,
          'F617: a draft that got a message is a chat, left alone')


def test_chat_drafts_f632(_tmp=None):
    page = W.page_html().decode()
    check("store.set(DRAFT_KEY(chatDraftKey(d)),d.text)" in page, 'F632: a kept draft puts its text back in its box after a reload')
    if not shutil.which('node'):
        return
    ds = [{'id': 'd1', 'at': 1}, {'id': 'd2', 'at': 2}]
    # textOf is not JSON: test via the stored text, the reload path (no textOf)
    kept, = logic_js([['chatDraftKeep', [dict(ds[0], text='hello'), ds[1]], 'main']])
    eq([(d['id'], d.get('text')) for d in kept], [('d1', 'hello')], 'F632: a draft with typed text stays when left; an empty one goes')
    kept, = logic_js([['chatDraftKeep', [dict(ds[0], text='  '), ds[1]], '+chat:d2']])
    eq([d['id'] for d in kept], ['d2'], 'F632: blank text is no text; the open draft stays')


if __name__ == '__main__':
    raise SystemExit(report([test_chat_drafts_f607, test_chat_drafts_f617, test_chat_drafts_f632]))
