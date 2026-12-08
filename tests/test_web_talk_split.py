"""F695: a chat on a wide screen is list and detail: the chats' list in a column on the left, the open chat (and its
session frame) in the narrower main column on the right; a phone (390px) keeps one column.

    python3 tests/test_web_talk_split.py   (the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402


def snapshot() -> dict:
    sessions = [{'name': f'c{i}', 'title': f'Chat number {i}', 'state': 'live', 'kind': 'chat'} for i in (1, 2, 3)]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': sessions, 'controls': U.controls(), 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async u => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    if (location.hash === '#lazy') document.documentElement.classList.add('lazy');  // B1035: the keys layout
    S.thread = 'c2'; render(true); await wait(300);
    const app = $('app'), l = $('talklist'), m = document.querySelector('.main').getBoundingClientRect();
    out.split = app.classList.contains('talksplit');
    out.list = l ? Math.round(l.getBoundingClientRect().width) : -1;
    out.rows = l ? [...l.querySelectorAll('[data-thread]')].map(b => b.dataset.thread) : [];
    out.on = l ? [...l.querySelectorAll('.thread.on')].map(b => b.dataset.thread) : [];
    out.main = {left: Math.round(m.left), width: Math.round(m.width), aw: Math.round(app.getBoundingClientRect().width)};
    FD.full = 0; feedRoom(document.querySelector('.main')); out.room = FD.wide;  // the session frame's size comes from the narrower column
    S.thread = ''; S.view = 'plan'; render(true); await wait(50);
    out.left = !app.classList.contains('talksplit');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_talk_split(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'talk.html'
    f.write_text(html, encoding='utf-8')
    for width, height, hash in ((390, 844, ''), (1280, 900, ''), (390, 844, '#lazy'), (1280, 900, '#lazy')):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}{hash[1:]}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri() + hash], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        check(o.get('split') and o.get('left'), f'an open chat marks the app as list and detail, only while one is open ({width}px)', o)
        mn = o.get('main') or {}
        check(abs((o.get('room') or 0) - mn.get('width', -9)) <= 1, f'the session frame takes its width from the chat column ({width}px)', o)
        if width >= 1100:
            check(o.get('list', 0) > 200, 'wide: the chats list is a column of its own', o)
            check(o.get('rows') == ['c1', 'c2', 'c3'] or sorted(o.get('rows') or []) == ['c1', 'c2', 'c3'], 'wide: the list holds every chat', o)
            check(o.get('on') == ['c2'], 'wide: the open chat is marked in the list', o)
            check(mn.get('left', 0) >= 260 + 200 and mn.get('left', 0) + mn.get('width', 0) <= mn.get('aw', 0) + 1, 'wide: the chat is in the narrower column on the right', o)
        else:
            check(o.get('list', 99) == 0, 'phone: no list column', o)
            check(mn.get('left', 99) <= 1 and mn.get('width') == mn.get('aw'), 'phone: the chat takes the whole width', o)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_talk_split)]))
