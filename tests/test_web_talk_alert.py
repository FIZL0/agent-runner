"""The run page, Talk's mic note (F523, F636): a short line by the mic while it cannot listen yet or is not working,
shown once per cause and gone after a few seconds or a tap; a mic not allowed keeps a mic-off mark on the button.

    python3 tests/test_web_talk_alert.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W  # noqa: E402
from _web import logic_js  # noqa: E402


def test_mic_alert_f523(_tmp=None):
    page = W.PAGE.read_text(encoding='utf-8')
    check("micAlertDraw(why)" in page and "el.id='micalert'" in page, 'F523: Talk draws the mic note')
    check('position:fixed;inset:0;margin:auto' not in page.split('.micalert{', 1)[1].split('}', 1)[0],
          'F636: the mic note is no overlay in the middle of the screen')
    check("box.insertBefore(el,box.querySelector('.talkrow'))" in page and 'small v-bad' in page,
          'F636: the mic note is a small v-bad line in Talk, by the mic button')
    check('MIC_NOTE_MS)' in page and 'el.onclick=' in page, 'F636: the note goes after a few seconds, or on a tap')
    check(".classList.toggle('denied',TK.perm==='denied')" in page and '.mic.denied::before' in page,
          'F636: a mic not allowed keeps a mic-off mark on the button')
    if not shutil.which('node'):
        print('  (no node here: the mic note states are skipped)')
        return
    no_sound = 'The mic was on, but no sound reached it. Type your message instead'
    got = logic_js([
        ['micAlert', 'The mic needs https or localhost', 'granted', False, False, ''],  # error: cannot listen here
        ['micAlert', '', 'denied', False, False, ''],             # not allowed
        ['micAlert', '', 'prompt', True, False, ''],              # waiting on Allow
        ['micAlert', '', 'granted', True, False, ''],             # starting
        ['micAlert', '', 'granted', False, False, no_sound],      # no audio
        ['micAlert', '', 'granted', False, False, 'Heard nothing (error: network)'],  # error
        ['micAlert', '', 'granted', False, False, 'Heard nothing (tap, after 3.0 s)'],  # no speech
        ['micAlert', '', 'granted', True, True, ''],              # listening works: gone
        ['micAlert', '', 'granted', False, False, ''],            # at rest: none
    ])
    heads = [g and g['head'] for g in got]
    eq(heads, ['The mic cannot listen here', 'The mic is not allowed', 'Allow the mic', 'Starting the mic…',
               'No sound reaches the mic', 'The mic stopped with an error', 'No speech was heard', None, None],
       'F523: each mic state has its note, and none once listening works')
    check('reload' in got[1]['text'] and 'Tap Allow' in got[2]['text'] and 'type' in got[4]['text'],
          'F523: the note says what to do (allow, reload, type instead)')
    check(all(len(g['head'] + g['text']) < 110 for g in got if g), 'F636: each note is short')
    keys = [g['key'] for g in got if g]
    eq(len(set(keys)), len(keys), 'F636: each cause has its own key')
    shows = logic_js([
        ['micNoteShows', got[1], []],
        ['micNoteShows', got[1], ['denied']],
        ['micNoteShows', got[2], ['denied']],
        ['micNoteShows', None, []],
    ])
    eq(shows, [True, False, True, False], 'F636: a cause shows once; a new cause shows again')


if __name__ == '__main__':
    raise SystemExit(report([test_mic_alert_f523]))
