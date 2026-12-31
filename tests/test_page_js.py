"""F789: the Needs you folds (askFold in agent_runner/page/070-plan.js) render the agent's text with md():
bold, code and '- ' lists show formatted, and the text stays escaped.

    python3 tests/test_page_js.py        (needs node)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, report

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'


def fn(src: str, name: str) -> str:
    i = src.index(f'function {name}(')
    depth, j = 0, src.index('{', i)
    while True:
        c = src[j]
        depth += c == '{'
        depth -= c == '}'
        j += 1
        if depth == 0:
            return src[i:j]


def test_ask_fold_md():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    shared = (PAGE / '030-shared.js').read_text()
    plan = (''.join((PAGE / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js')))
    text = 'Needs a **login** first.\n\nRun `gh auth` then:\n\n- one\n- two <x>'
    js = '\n'.join([
        "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');",
        "const taskLinks=h=>h, taskIds=()=>[], foldIn=(k,h)=>h, I={chev:''};",
        "const S={askFold:{why:true}};",
        fn(shared, 'md'), fn(plan, 'askFold'),
        f"console.log(JSON.stringify(askFold('why','Why it waits',{{text:{json.dumps(text)}}})));",
    ])
    out = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
    check('<b>login</b>' in out, 'bold shows formatted')
    check('<code>gh auth</code>' in out, 'code shows formatted')
    check('<ul><li>one</li><li>two &lt;x&gt;</li></ul>' in out, 'a list shows as a list, escaped')
    check('**' not in out and not re.search(r'<x>', out), 'no raw markdown or unescaped tags')


if __name__ == '__main__':
    raise SystemExit(report([test_ask_fold_md]))
