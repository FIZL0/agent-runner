"""The run page, Chats list (F748): a chat whose box keeps unsent text shows a small Draft line.

    python3 tests/test_web_chats_unsent.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W  # noqa: E402
from _web import logic_js  # noqa: E402


def test_chats_unsent_f748(_tmp=None):
    page = W.page_html().decode()
    check('unsentRow(sideRow(x),x,un)' in page, 'F748: the Chats rows are marked')
    check('.dsub.unsent' in page, 'F748: the Draft line has its style')
    if not shutil.which('node'):
        print('  (no node here: the helper is skipped)')
        return
    rows = [{'name': 'a'}, {'name': 'b'}, {'name': 'c'}, {'name': 'd'}]
    names, none, html, plain = logic_js([
        ['chatUnsentNames', rows, {'a': 'hello', 'b': '', 'c': '  \n\t'}],
        ['chatUnsentNames', rows, None],
        ['chatUnsentMark', '<button class="thread"><span class="t"><span class="tt">Main</span></span></button>'],
        ['chatUnsentMark', '<form></form>'],
    ])
    eq(names, ['a'], 'F748: only kept text that is not blank is a draft')
    eq(none, [], 'F748: nothing kept, no drafts')
    check('<span class="tt">Main</span><span class="dsub unsent">Draft</span></span>' in html, 'F748: the row gets the Draft label under its name', html)
    eq(plain, '<form></form>', 'F748: a row with no name (renaming) is left as is')


if __name__ == '__main__':
    raise SystemExit(report([test_chats_unsent_f748]))
