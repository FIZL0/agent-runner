"""B917: a tap on the agent CLI's own jump pill ("1 new message (ctrl+End) ↓") is the row it is on: the page presses
Ctrl+End for it; a tap on any other row is not."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner/page'
LOGIC = (PAGE / '020-chats.logic.js').read_text(encoding='utf-8')
CHATS = (PAGE / '090-chats.js').read_text(encoding='utf-8')

FAKE = r'''
const FD={foot:{jump:true}};
const rows=['some words','','                 1 new message (ctrl+End) ↓','> '];
const f={el:{getBoundingClientRect:()=>({top:10})},cell:20,
  t:{cols:60,buffer:{active:{viewportY:5,getLine:y=>rows[y-5]==null?null:{translateToString:()=>rows[y-5]}}}}};
const out={pill:feedPillTap(f,10+2*20+5),words:feedPillTap(f,10+5),past:feedPillTap(f,10+9*20)};
FD.foot={jump:false};out.nopill=feedPillTap(f,10+2*20+5);
console.log(JSON.stringify(out));
'''


def test_pill_tap():
    print('B917: a tap on the pill row is Ctrl+End; other rows are clicks')
    if not shutil.which('node'):
        print('  (no node: skipped)')
        return
    parts = [re.search(p, s, re.S) for p, s in (
        (r'const FEED_PILL=.*?\n', LOGIC), (r'const FEED_JUMP=.*?\n', LOGIC), (r'const feedCells=.*?\n|function feedCells\(.*?\n\}\n', LOGIC),
        (r'const feedJump=.*?\n', LOGIC), (r'const FEED_TO_END=.*?\nfunction feedPillTap\(f,y\)\{.*?\n\}\n', CHATS))]
    check(all(parts), 'the parts are found', [bool(p) for p in parts])
    js = ''.join(p.group(0) for p in parts) + FAKE
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(r.returncode, 0, r.stderr)
    eq(json.loads(r.stdout), {'pill': True, 'words': False, 'past': False, 'nopill': False}, 'only the pill row, while it shows')
    check("feedPillTap(f,y)){f.t.input(FEED_TO_END,true)" in CHATS, 'feedClick sends Ctrl+End for it')


if __name__ == '__main__':
    raise SystemExit(report([test_pill_tap]))
