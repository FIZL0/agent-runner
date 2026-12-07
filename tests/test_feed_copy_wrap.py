"""B1009: the session's text (Text sheet, Copy all) gives a long command as one line: rows the terminal wrapped for
display are joined, only real newlines stay."""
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
const S={};const openSheet=()=>{};const toast=()=>{};
const rows=[['$ echo a-very-long',false],[' tail',true],['$ ./run --mod ',false],['~/starter-mod/starter --play',true],['next line   ',false],['',false]];
const feedTerm=()=>({rows:rows.length-1,buffer:{active:{viewportY:1,getLine:y=>rows[y]&&({isWrapped:rows[y][1],translateToString:tr=>tr?rows[y][0].replace(/\s+$/,''):rows[y][0]})}}});
feedText();console.log(JSON.stringify(S.feedText));
'''


def test_wrapped_rows_join():
    print('B1009: a wrapped command copies as one line')
    if not shutil.which('node'):
        print('  (no node: skipped)')
        return
    parts = [re.search(p, s, re.S) for p, s in (
        (r'function feedWords\(.*?\n', LOGIC), (r'function feedText\(\)\{.*?openSheet\(\'text\'\)\}\n', CHATS))]
    check(all(parts), 'the parts are found', [bool(p) for p in parts])
    js = ''.join(p.group(0) for p in parts) + FAKE
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    eq(r.returncode, 0, r.stderr)
    eq(json.loads(r.stdout), '$ echo a-very-long tail\n$ ./run --mod ~/starter-mod/starter --play\nnext line',
       'wrapped rows join as written (space at the wrap kept, a line wrapped in from above whole), real lines stay')


def test_reply_code_one_line():
    print('B1009: a long command in a reply code block stays one line, shown unwrapped')
    shared = (PAGE / '030-shared.js').read_text(encoding='utf-8')
    css = (PAGE / '060-shared.css').read_text(encoding='utf-8')
    check(re.search(r'\.a pre\{[^}]*white-space:pre[;}]', css), 'reply pre shows no soft wraps')
    check('<pre><code>${esc(p.replace(/\\n$/,\'\'))}</code></pre>' in shared, 'md puts a fence\'s text in pre as written')


if __name__ == '__main__':
    raise SystemExit(report([test_wrapped_rows_join, test_reply_code_one_line]))
