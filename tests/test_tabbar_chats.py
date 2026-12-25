#!/usr/bin/env python3
"""F849: the phone tab bar's Chats opens the sidebar's chats list as the whole page, not the chat switcher popup.

    python3 tests/test_tabbar_chats.py      (headless Chromium when there is one; a few seconds)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

from agent_runner import web as W  # noqa: E402

PAGE = Path(W.__file__).with_name('page')

DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
takeSnap(JSON.parse(JSON.stringify(FAKE)));S.view='needs';S.thread=null;render(true);await wait(200);
const t=document.querySelector('#tabbar [data-chatstab]');out.tab=!!t;out.popup=!!document.querySelector('#tabbar [data-chats]');
t.click();await wait(300);
const side=$('side').getBoundingClientRect();
out.sheet=S.sheet;out.drawer=S.drawer;out.whole=$('side').classList.contains('wholechats');out.sideW=side.width;out.winW=innerWidth;
out.cur=!!document.querySelector('#tabbar [data-chatstab][aria-current="page"]');
out.tabTop=$('tabbar').getBoundingClientRect().top;out.sideBottom=side.bottom;
history.back();await wait(400);
out.afterDrawer=S.drawer;out.afterView=S.view;out.afterWhole=$('side').classList.contains('wholechats');
document.querySelector('[data-menu]').click();await wait(300);
out.menuWhole=$('side').classList.contains('wholechats');out.menuCur=!!document.querySelector('#tabbar [data-chatstab][aria-current="page"]');
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_source():
    js = (PAGE / '152-tabbar.js').read_text(encoding='utf-8')
    check('aria-haspopup' not in js, 'the tab bar has no popup button')
    check('data-chatstab' in js, 'the tab bar has its own Chats button')


def test_page():
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    sys.path.insert(0, str(Path(__file__).parent))
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'tab.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'the page runs to its end', o.get('error'))
    eq((o.get('tab'), o.get('popup')), (True, False), 'the tab bar has Chats, not the popup button')
    eq((o.get('sheet'), o.get('drawer'), o.get('whole'), o.get('cur')), ('', True, True, True), 'Chats opens the sidebar as the whole page, tab current')
    check(o.get('sideW') == o.get('winW') and o.get('sideBottom', 9e9) <= o.get('tabTop', 0) + 1, 'the list fills the page above the tab bar', o)
    eq((o.get('afterDrawer'), o.get('afterView'), o.get('afterWhole')), (False, 'needs', False), 'Back returns to where it was')
    eq((o.get('menuWhole'), o.get('menuCur')), (False, False), 'the ☰ menu still opens the narrow sidebar')


if __name__ == '__main__':
    raise SystemExit(report([test_source, test_page]))
