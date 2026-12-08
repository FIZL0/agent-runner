"""F692: Needs you on a wide screen is list and detail: the list on the left, the open item's sheet a pane on the right
with no scrim; a phone (390px) keeps one column and the sheet over it.

    python3 tests/test_web_needs.py   (the real page in headless Chromium; skipped without it)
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
    needs = [{'id': f'F{i}', 'title': f'Task {i}', 'kind': 'F', 'ask': f'Pick a colour for thing {i}', 'what': f'Pick a colour for thing {i}'} for i in (1, 2)]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': needs, 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [], 'controls': U.controls(), 'queue': [], 'shelved': []}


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
    S.view = 'needs'; render(true); await wait(200);
    const app = $('app'), aw = app.getBoundingClientRect().width;
    out.split = app.classList.contains('needsplit');
    out.pad = parseFloat(getComputedStyle($('body')).paddingRight);
    out.hint = getComputedStyle(document.querySelector('.main'), '::after').content;
    needOpen('F1'); await wait(600);
    const r = $('sheet').getBoundingClientRect();
    out.sheet = {left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), aw: Math.round(aw)};
    out.scrim = getComputedStyle($('sheetscrim')).display;
    out.open = app.classList.contains('needopen');
    out.marked = [...document.querySelectorAll('#body .card.needon')].map(c => c.dataset.k);
    S.view = 'plan'; S.sheet = ''; render(true); await wait(50);
    out.left = !app.classList.contains('needsplit');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_needs_split(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'needs.html'
    f.write_text(html, encoding='utf-8')
    for width, height in ((390, 844), (1280, 900)):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        check(o.get('split') and o.get('open') and o.get('left'), f'Needs you marks the app as list and detail, only while it shows ({width}px)', o)
        s = o.get('sheet') or {}
        if width >= 1100:
            check(o.get('pad', 0) > 200, 'wide: the list keeps to the left half', o)
            check('Pick an item' in (o.get('hint') or ''), 'wide: nothing open, the right pane says to pick one', o)
            check(s.get('left', 0) >= (s.get('aw', 0) + 260) / 2 - 2 and s.get('right') == s.get('aw') and s.get('top', 0) > 20, 'wide: the open item is a pane on the right, under the top bar', o)
            check(o.get('marked') == ['need:F1'], 'wide: the open item is marked in the list', o)
            check(o.get('scrim') == 'none', 'wide: no scrim over the list', o)
        else:
            check(o.get('pad', 99) < 40, 'phone: one column', o)
            check(s.get('left', 99) <= 1 and o.get('scrim') != 'none', 'phone: the open item is the sheet over the list', o)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_needs_split)]))
