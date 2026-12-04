"""F478: a task control (hold, to the top, remove, put back) shows its result at once: the row is marked saving while its
action is in the outbox, and goes back when it is refused (agent_runner/page/090-live.logic.js, 072-plan-menu.js).

    python3 tests/test_page_logic.py        (needs node)
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W
from _web import logic_js

DID = [{'id': 'F1', 'cid': 'a'}, {'id': 'F2', 'cid': 'b'}, {'id': 'F3', 'cid': 'c'}, {'id': 'F4', 'cid': 'd'}]


def test_held_state():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    box = [{'cid': 'a', 'state': 'sending'}, {'cid': 'b', 'state': 'failed', 'err': 'no such task'},
           {'cid': 'c', 'state': 'sending', 'heldAt': 1}]
    r = logic_js([['rowPress', DID, box], ['rowPress', DID, []], ['rowPress', [], box],
                  ['rowShows', 'menu_hold:F1'], ['rowShows', 'menu_restore:F1'], ['rowShows', 'pause:'],
                  ['rowShows', 'slot_add:']])
    eq(r[0], {'saving': ['F1', 'F3'], 'failed': ['F2']}, 'sending rows are saving; a refused one is failed, not saving')
    eq(r[1], {'saving': [], 'failed': []}, 'settled (gone from the outbox): neither')
    eq(r[2], {'saving': [], 'failed': []}, 'nothing pressed: nothing marked')
    eq(r[3:], [True, True, False, False], 'a task control\'s row shows its result, a run control\'s button has its own rule')
    # per control: hold, to the top, remove, put back (the row menu's), a move by the grip, Wait for…
    for k in ['menu_hold', 'menu_unhold', 'menu_top', 'menu_remove', 'menu_restore', 'grip', 'waitset']:
        menu = k.startswith('menu_')
        d = [{'id': 'F9', 'cid': 'x', 'k': k}] if menu else []
        sending = [{'cid': 'x', 'state': 'sending', **({} if menu else {k: 'F9'})}]
        failed = [{'cid': 'x', 'state': 'failed', 'err': 'no', **({} if menu else {k: 'F9'})}]
        s, f = logic_js([['rowPress', d, sending], ['rowPress', d, failed]])
        eq(s['saving'], ['F9'], f'{k}: the row is saving while it is sent')
        check('F9' not in f['saving'], f'{k}: a refused one is no longer saving')
        if menu:
            eq(f['failed'], ['F9'], f'{k}: and is failed, so the row goes back')


def test_same_files_wait():
    """B974: a queued task whose files meet a task taken by hand (or a slot's) says what it waits for, not Ready."""
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    taken = {'id': 'B973', 'state': 'ready', 'files': ['agent_runner/page/**', 'tests/test_page_logic.py'],
             'under_way': True, 'way': {'words': 'Taken by hand'}}
    me = {'id': 'B902', 'state': 'ready', 'files': ['agent_runner/page/**', 'tests/test_page_logic.py']}
    other = {'id': 'F5', 'state': 'ready', 'files': ['agent_runner/merge.py']}
    dirs = {'id': 'F6', 'state': 'ready', 'files': ['agent_runner/page/**']}
    one = {'id': 'F7', 'state': 'ready', 'files': ['tests/test_page_logic.py']}
    slot = {'id': 'F8', 'state': 'running s1 3m', 'files': ['agent_runner/merge.py']}
    merging = {'id': 'F9', 'state': 'ready', 'files': ['agent_runner/merge.py'], 'under_way': True,
               'way': {'words': 'Merging'}}
    q = [taken, me, other, dirs, one]
    r = logic_js([['planWords', me, [], q], ['planWords', other, [], q], ['planWords', dirs, [], q],
                  ['planWords', one, [], [taken, one]], ['planWords', other, [], [slot, other]],
                  ['planWords', other, [], [merging, other]], ['planWords', me, []]])
    eq(r[0], 'Waits for B973 (same files)', 'a task on the files of one taken by hand waits for it')
    eq(r[1], 'Ready to start when a slot is free', 'other files: ready')
    eq(r[2], 'Waits for B973 (same files)', 'two whole-directory globs on one dir meet')
    eq(r[3], 'Waits for B973 (same files)', 'a named file meets the other\'s named file')
    eq(r[4], 'Waits for F8 (same files)', 'a slot\'s task holds its files too')
    eq(r[5], 'Ready to start when a slot is free', 'a merging task holds only what it changed: not judged here')
    eq(r[6], 'Ready to start when a slot is free', 'no queue given: as before')


def test_slot_name():
    """B902: each Now row's square holds its slot's name, drawn in the page's text colour."""
    page = W.PAGE.read_text(encoding='utf-8')
    check('<span class="who">${esc(s.name)}</span>' in page, 'the square holds the slot\'s name')
    css = page.split('.who{', 1)[1].split('}', 1)[0] if '.who{' in page else ''
    check('color:var(--fg)' in css and '-webkit-text-fill-color:currentColor' in css, 'drawn in the text colour')


def test_page():
    page = W.PAGE.read_text(encoding='utf-8')
    for pat, what in [('rowPress(PM.did,S.ob)', 'the row menu reads where each press stands'),
                      ('qmenu${q.saving?', 'the dots are marked while saving'), ('.qmenu.saving', 'and the mark is styled'),
                      ("if(x&&x.state==='failed')return false", 'a refused press is dropped, so the row is drawn as the snapshot says'),
                      ('rowShows(ck)||', 'no success toast for a task control: the row shows it')]:
        check(pat in page, what)


if __name__ == '__main__':
    raise SystemExit(report([test_held_state, test_same_files_wait, test_slot_name, test_page]))
