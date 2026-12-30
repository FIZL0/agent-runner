"""B1065, F870a: a Needs you card opens the same need sheet in the Needs you view as on Home, at 390px and 1000px+, and
the sheet closes once and for good by Esc, by its Close button and by a click on its scrim, and stays closed.

    python3 tests/test_web_need_close.py   (the real page in headless Chromium; skipped without it)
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

LONG = 'Choose how the outcome is reported to the person who reads History later, ' * 6


def snapshot() -> dict:
    needs = [{'id': 'F1', 'title': LONG.strip(), 'kind': 'F', 'ask': 'Pick a colour for thing 1', 'what': 'Pick a colour for thing 1',
              'options': [{'name': 'Red'}, {'name': 'Blue'}]}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': needs, 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [], 'controls': [], 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async u => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  const exp = () => { const s = document.querySelector('#sheet'); return s && !s.hidden && s.classList.contains('open') && s.querySelector('[data-closesheet]') ? s : null };
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.view = 'needs'; render(true); await wait(200);
    const tap = el => { el.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); el.dispatchEvent(new MouseEvent('mousedown', {bubbles: true})); if (el.focus) el.focus(); el.dispatchEvent(new PointerEvent('pointerup', {bubbles: true})); el.dispatchEvent(new MouseEvent('mouseup', {bubbles: true})); el.click() };
    const open = async () => { tap(document.querySelector('#body [data-needopen="F1"]')); await wait(400); return !!exp() };
    const esc = async () => { const t = document.activeElement || document.body; t.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true})); await wait(300) };
    const outside = () => document.querySelector('#sheetscrim');
    const drawn = () => { const s = exp(); return s ? s.innerHTML.replace(/\s+/g, ' ') : '' };
    S.view = 'home'; render(true); await wait(200);
    out.homeOpened = await open(); out.home = drawn(); await esc();
    out.inlineGone = !document.querySelector('.needexp,.app.needinline');
    S.view = 'needs'; render(true); await wait(200);
    out.opened = await open(); out.same = !!out.home && drawn() === out.home; out.noInline = !document.querySelector('#body .needexp,.app.needinline');
    await esc(); out.escCloses = !exp();
    await wait(600); out.escStays = !exp();
    out.reopened = await open();
    tap(exp().querySelector('[data-closesheet]')); await wait(300); out.xCloses = !exp();
    await wait(600); out.xStays = !exp();
    out.reopened2 = await open();
    await esc(); await open();
    const o = outside(); out.outsideTag = o ? o.tagName + '.' + o.className : '';
    tap(o); await wait(300); out.outsideCloses = !exp();
    await wait(600); out.outsideStays = !exp();
    await esc(); out.escAfter = !exp();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_need_close(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'needclose.html'
    f.write_text(html, encoding='utf-8')
    for width, height in ((390, 844), (1000, 900), (1280, 900)):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        print(f'  {width}px: ' + str({k: v for k, v in o.items() if k != 'home'}))
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        for k in ('homeOpened', 'opened', 'reopened', 'reopened2', 'same', 'noInline', 'inlineGone'):
            check(o.get(k), f'a tap opens the same popup as Home: {k} ({width}px)', o)
        for k in ('escCloses', 'escStays', 'xCloses', 'xStays', 'outsideCloses', 'outsideStays', 'escAfter'):
            check(o.get(k), f'the card closes and stays closed: {k} ({width}px)', o)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_need_close)]))
