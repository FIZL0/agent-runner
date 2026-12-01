"""The run page, Talk's mic alert (F523): a large centred message while the mic cannot listen yet or is not working.

    python3 tests/test_web_talk_alert.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W  # noqa: E402
from _web import logic_js  # noqa: E402


def test_mic_alert_f523(_tmp=None):
    page = W.PAGE.read_text(encoding='utf-8')
    check("micAlertDraw(why);" in page and "el.id='micalert'" in page, 'F523: Talk draws the mic alert')
    check('.micalert{position:fixed;inset:0;margin:auto' in page, 'F523: the mic alert sits in the middle of the screen')
    if not shutil.which('node'):
        print('  (no node here: the mic alert states are skipped)')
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
       'F523: each mic state has its centred message, and none once listening works')
    check('reload' in got[1]['text'] and 'Tap Allow' in got[2]['text'] and 'type' in got[6]['text'],
          'F523: the message says what to do (allow, reload, type instead)')


if __name__ == '__main__':
    raise SystemExit(report([test_mic_alert_f523]))
