#!/usr/bin/env python3
"""F733d: the Review tab: changes waiting for approval listed like a pull request inbox; Needs you keeps one line.

    python3 tests/test_web_review.py        (the real page in headless Chromium, 390px wide; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402


def snapshot() -> dict:
    changes = [{'id': 'F1', 'key': 'F1@abc123', 'title': 'Faster send', 'held': ''},
               {'id': 'F2', 'key': 'F2@def456', 'title': 'A clearer error when the network is down', 'held': ''}]
    pitch = {'label': 'PITCH', 'id': 'pitch1', 'concept': '', 'title': '', 'what': 'Approve 2 changes to push',
             'url': '', 'ask': 'Approve 2 changes to push', 'ask_short': 'Approve 2 changes to push', 'age': '2h',
             'detail': '', 'changes': changes, 'keys': [x['key'] for x in changes],
             'options': ['Approve', 'Not this: reopen', 'Not this: drop'], 'acts': []}
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'concepts': [], 'log': [],
            'release_acts': [], 'releases': [], 'sessions': [], 'controls': U.controls(), 'queue': [], 'shelved': [],
            'needs': [], 'review': [pitch], 'needs_review': {'count': 2, 'line': '2 changes to review'}}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), all = s => Array.from(document.querySelectorAll(s));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    goView('needs'); await wait();
    out.needs = {line: all('[data-k="reviewline"]').map(e => e.textContent), cards: all('.card.need').length,
                 empty: ((document.querySelector('[data-k="reviewline"]') || {}).parentElement || document.body).textContent.includes('Nothing needs you.')};
    goView('review'); await wait();
    out.review = {rows: all('.reviewchg').map(e => e.textContent), keys: all('[data-revapprove]').map(e => e.dataset.keys),
                  title: (document.querySelector('#top .title') || {}).textContent || ''};
    if (location.hash !== '#keep') { S.snap.review = []; S.snap.needs_review = null; render(true); await wait();
      out.none = document.body.textContent.includes('No change waits for your approval.'); takeSnap(JSON.parse(JSON.stringify(FAKE))); render(true); }
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.hidden = true; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def page_file(tmp: Path) -> Path:
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'review.html'
    f.write_text(html, encoding='utf-8')
    return f


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    f = page_file(tmp)
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844',
           f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out" hidden="">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    n, v = o.get('needs') or {}, o.get('review') or {}
    eq(len(n.get('line') or []), 1, 'Needs you shows one review line')
    check('2 changes to review' in ''.join(n.get('line') or []), 'it says how many', n)
    eq(n.get('cards'), 0, 'and no pitch card')
    check(not n.get('empty'), 'nor "Nothing needs you."', n)
    eq(len(v.get('rows') or []), 2, 'the Review tab lists each change')
    eq(v.get('keys'), ['F1@abc123', 'F2@def456', 'F1@abc123 F2@def456'], 'Approve and Approve all send the keys shown')
    eq(v.get('title'), 'Review', 'its title')
    check(o.get('none'), 'an empty Review tab says so', o)


if __name__ == '__main__':
    sys.exit(report([in_tmp(test_page)]))
