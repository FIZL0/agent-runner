"""F650: a DECIDE question or answer wider than its box scrolls sideways on its own (.marq); a short one does not.

    python3 tests/test_web_marquee.py        (the real page in headless Chromium, 390px wide; skipped without it)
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


def snapshot() -> dict:
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Chat', 'state': 'live'}], 'controls': U.controls(), 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 60)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; render(true); await wait();
    const long = 'Should the run page scroll a long question sideways on its own so the whole text can be read on a phone?';
    const c = document.createElement('div'); c.className = 'card qcard qmin';
    c.innerHTML = `<div class="row"><span class="grow ell" id="ql">${long}</span></div><div class="row"><span class="grow ell" id="qs">Short?</span></div>`
      + `<div class="btns"><button class="btn" id="bl" style="white-space:nowrap;max-width:200px">${long}</button><button class="btn" id="bs">Yes</button></div>`;
    const dock = one('#dock'); dock.hidden = false; dock.prepend(c); await wait(200);
    const has = s => one(s).classList.contains('marq');
    out.ql = has('#ql'); out.qs = has('#qs'); out.bl = has('#bl'); out.bs = has('#bs');
    out.anim = one('#ql').classList.contains('marqstop'); out.ws = getComputedStyle(one('#ql')).whiteSpace;
    { const b = one('#bl');
      if (b._marqMs) { marqStep(b._marq0 + b._marqMs * 0.6); out.slid = b.scrollLeft > 20; marqStep(b._marq0 + b._marqMs * 0.05); out.rest = b.scrollLeft } }
    render(true); await wait(200); out.again = has('#ql') && !has('#qs') && !has('#bs');
    one('#ql').dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); await wait(200);
    out.tapped = [has('#ql'), one('#ql').classList.contains('marqstop')];
    one('#qs').textContent = long; await wait(200); out.grown = has('#qs');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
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
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'marq.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    calm = subprocess.run([*cmd, '--force-prefers-reduced-motion', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', calm.stdout, re.S)
    c = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')) if m else {}
    eq([c.get('ql'), c.get('anim'), c.get('ws')], [False, True, 'normal'], 'under reduced motion the words wrap and do not slide')
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    eq(o.get('ql'), True, 'an overflowing DECIDE question gets the scrolling class')
    eq(o.get('qs'), False, 'a short one does not')
    eq(o.get('bl'), True, 'an overflowing answer button gets it')
    eq(o.get('bs'), False, 'a short answer button does not')
    eq(o.get('anim'), False, 'it is not wrapped')
    eq(o.get('slid'), True, 'the words in a button are scrolled left mid-slide')
    eq(o.get('rest'), 0, 'and rest at the start in the first pause')
    eq(o.get('again'), True, 'a redraw keeps it (measured without the slide)')
    eq(o.get('tapped'), [False, True], 'a tap stops it and lets the words wrap')
    eq(o.get('grown'), True, 'words that grow past the box start to slide')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
