"""B1021: an old chat opens still: its task card (from /live) stands in the dock from the first paint, as it was last seen,
and no later part (the /live answer, the card minimizing itself) moves the dock, so the session above it does not shift.

    python3 tests/test_web_chat_still.py        (the real page in headless Chromium, run twice as two visits; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402

LIVE = {'ok': True, 'tasks': [], 'about': ['F1', 'F2']}


def snapshot() -> dict:
    q = [{'id': 'F1', 'title': 'First task', 'state': 'queued'}, {'id': 'F2', 'title': 'Second task', 'state': 'queued'}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Chat', 'state': 'live', 'about': ['F1', 'F2']}], 'controls': U.controls(), 'queue': q, 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

# one visit: the chat opens with no /live yet, then /live comes, then the card's own time passes
DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  const dock = () => { const d = one('#dock'); return d ? Math.round(d.getBoundingClientRect().top) : null };
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.frame = document.createElement('iframe');
    one('.main').classList.add('sess'); render(true); await wait(100);
    out.first = dock();
    FD.live = JSON.parse(JSON.stringify(LIVE)); if (typeof chatTaskKeep === 'function') chatTaskKeep('c1', FD.live); render(true); await wait(100);
    out.live = dock();
    await wait(4500); render(true); await wait(100);
    out.later = dock();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def visit(chrome: str, f: Path, tmp: Path, width: int = 600) -> dict | None:
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=20000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return None
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    return o


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER.replace('LIVE', json.dumps(LIVE)) + '</body>', 1)
    f = tmp / 'still.html'
    f.write_text(html, encoding='utf-8')
    one = visit(chrome, f, tmp)
    if not one:
        return
    print('  dock top, first-ever visit:', one)
    eq(one['live'], one['first'], 'B1037: the first-ever visit: the card stands from the first paint (the snapshot names its tasks)')
    wide = visit(chrome, f, tmp / 'w', 1280)
    if wide:
        eq(wide['live'], wide['first'], 'B1037: first-ever visit at 1280 wide: no shift')
    two = visit(chrome, f, tmp)
    if not two:
        return
    print('  dock top, second visit:', two)
    eq(two['live'], two['first'], 'the chat opened again: its card stands from the first paint, so /live moves nothing')
    eq(two['later'], two['live'], 'and the card does not minimize itself later: it comes back as it was left')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
