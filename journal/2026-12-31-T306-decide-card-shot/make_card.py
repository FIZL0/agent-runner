"""T306: build a static page holding a DECIDE and a BLOCKED Needs you card, drawn by the page's own needTap and CSS, for `run shot`."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from _web import logic_js  # noqa: E402
from agent_runner.web_urls import PAGE  # noqa: E402

none = {k: [] for k in ('lead', 'steps', 'expect', 'notes', 'shots')}
title = 'The bottom of the live output is hidden behind the buttons'
q = 'Fix it now, or wait and record it?'
row = {'id': 'B1279', 'label': 'DECIDE', 'age': '4h', 'ask': q, 'title': title,
       'detail': {**none, 'said': 'Choose', 'where': '', 'title': title, 'summary': q, 'question': q}}
blocked = {**row, 'label': 'BLOCKED', 'detail': {**row['detail'], 'question': ''}}
deci, blk = logic_js([['needTap', row], ['needTap', blocked]])
page = PAGE.read_text(encoding='utf-8')
css = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', page, re.S))
card = lambda h: f'<div class="card need">{h}</div>'
out = Path(sys.argv[1])
out.write_text(f'<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>{css}</style></head>'
               f'<body><main style="padding:12px">{card(deci)}{card(blk)}</main></body></html>', encoding='utf-8')
print(out)
