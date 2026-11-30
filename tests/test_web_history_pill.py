"""F573: while Claude Code's own jump pill shows, an upward step takes the session to its end (Ctrl+End, once) and the
page's history stands in from there with the steps that waited."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner/page'
HIST = (PAGE / '092-history.js').read_text(encoding='utf-8')
CHATS = (PAGE / '090-chats.js').read_text(encoding='utf-8')

FAKE = r'''
const FEED_TO_END='\x1b[1;5F';
const HX={n:'a',st:'',none:false};const FD={n:'a',foot:{jump:true}};
const sent=[], wheeled=[];let may=false;
const feedScreen=()=>({t:{input:s=>sent.push(s)}});
const pastMay=()=>may;const pastWheel=px=>{wheeled.push(px);return true};
const out={down:pastPill(10),up:pastPill(-30)};pastPill(-20);
out.sent=sent.length;pastPillGo();out.early=wheeled.length;
may=true;FD.foot={jump:false};pastPillGo();out.wheeled=wheeled;out.left=HX.pill;
out.nopill=pastPill(-5);
console.log(JSON.stringify(out));
'''


def test_pill():
    print('F573: Ctrl+End once, then the steps go to the history')
    if not shutil.which('node'):
        print('  (no node: skipped)')
        return
    m = re.search(r'const PAST_PILL=.*?\nfunction pastPillGo\(\)\{.*?\n\}\n', HIST, re.S)
    check(bool(m), 'the parts are found')
    r = subprocess.run(['node', '-e', m.group(0) + FAKE], capture_output=True, text=True, timeout=60)
    eq(r.returncode, 0, r.stderr)
    eq(json.loads(r.stdout), {'down': False, 'up': True, 'sent': 1, 'early': 0, 'wheeled': [-50], 'left': 0, 'nopill': False}, 'one Ctrl+End, the steps after')
    check('return pastPill(px)' in HIST, 'pastWheel hands its step to pastPill')
    check('pastPillGo();return}' in HIST, 'pastSee goes on')
    check("typeof pastPill==='function'&&pastPill(by))return;" in CHATS, 'a drag on the touch layer too')


if __name__ == '__main__':
    raise SystemExit(report([test_pill]))
