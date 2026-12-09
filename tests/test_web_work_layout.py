#!/usr/bin/env python3
"""B1043: the Work page is one column at every width: no side or rail grid, every section the same full width.

    python3 tests/test_web_work_layout.py       (the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402

LONG = 'Talk on iPhone Safari (iOS 18.7, run 0.86.0): after Stop the mic cannot listen yet (permission asked again) ' * 2
WORD = 'https://example.com/' + 'averyveryverylongunbrokenword' * 6


def snapshot() -> dict:
    t = lambda i, title='', **k: {'id': i, 'title': title or LONG, 'state': 'ready', 'section': 'Next', 'acts': [],  # noqa: E731
                                  'menu': ['menu_hold', 'menu_top', 'menu_remove'], 'grip': True, 'after': [], 'after_title': '',
                                  'blocked': False, **k}
    return {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'sessions': [],
            'release_acts': [], 'controls': U.controls(), 'releases': [],
            'usage': [{'name': 'Claude 5h', 'pct': 40}],
            'queue': [t('B1'), t('B2', WORD), t('F3', state='after', after=['B1'], after_title='B1 ' + LONG),
                      t('F4', state='parked', section='Parked', menu=[], grip=False)],
            'scheduled': [{'id': 'R5', 'title': LONG, 'date': '2026-12-03', 'when': 'Wed 3 Dec 2026'}],
            'lately': [{'id': 'B6', 'kind': 'landed', 'title': LONG, 'at': '2026-11-30T10:00:00Z'},
                       {'id': 'B7', 'kind': 'landed', 'title': WORD, 'at': '2026-11-30T09:00:00Z'}],
            'shelved': [{'id': 'X9', 'title': LONG, 'section': 'Next', 'ask': LONG, 'state': 'shelved'}]}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => {
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 50));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE))); goView('plan'); await wait();
    S.workOpen = {parked: 1}; render(true); await wait();
    const m = document.querySelector('.workmain'), cs = getComputedStyle(m);
    out.grid = [cs.display, cs.gridTemplateColumns];
    out.boxes = [...document.querySelectorAll('.workside,.workrail')].map(e => getComputedStyle(e).display);
    const ps = [...m.querySelectorAll('.workpart')].filter(e => e.offsetParent);
    out.lefts = [...new Set(ps.map(e => Math.round(e.getBoundingClientRect().left)))];
    out.widths = [...new Set(ps.map(e => Math.round(e.getBoundingClientRect().width)))];
    out.order = ps.sort((x, y) => x.getBoundingClientRect().top - y.getBoundingClientRect().top).map(e => e.dataset.part);
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.append(pre);
})();
</script>"""


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'work.html'
    f.write_text(html, encoding='utf-8')
    for w in (390, 820, 960, 1280, 1440):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={w},900', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
        r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        if os.environ.get('SHOW'):  # a look at it: SHOW=/tmp/work.png
            subprocess.run([*cmd, f'--screenshot={os.environ["SHOW"]}{w}.png', f.as_uri()], capture_output=True, timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, 'Chromium runs the page', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, 'to its end', o.get('error'))
        if 'error' in o:
            continue
        check(o['grid'][0] != 'grid', f'{w}px: Work is no grid', o['grid'])
        eq(o['boxes'], [b for b in o['boxes'] if b == 'contents'], f'{w}px: no side or rail column box')
        eq(len(o['lefts']), 1, f'{w}px: every shown section starts at the same left edge {o["lefts"]}')
        eq(len(o['widths']), 1, f'{w}px: and has the same full width {o["widths"]}')
        if w >= 820:
            eq(o['order'], ['now', 'needs', 'upnext', 'landed', 'parked', 'scheduled'], f'{w}px: sections in order')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
