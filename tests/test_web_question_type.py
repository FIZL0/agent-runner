"""B896: while a picked answer is held ('Sending “…”' with Undo), the message box takes typing at once, and keeps it.

    python3 tests/test_web_question_type.py        (the real page in headless Chromium; skipped without it)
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

ASK = {'id': 'u1', 'question': 'Which look?', 'options': [{'name': 'Full', 'rec': True}, {'name': 'Small', 'rec': False}]}


def snapshot() -> dict:
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Chat', 'state': 'live'}], 'controls': U.controls(), 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
const MM = window.matchMedia.bind(window); window.matchMedia = q => q === '(pointer:coarse)' ? {matches: true, addEventListener() {}, addListener() {}} : MM(q);
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; render(true); await wait();
    FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.live = {ok: true, ask: ASK, tasks: []}; one('.main').classList.add('sess'); QN.back = 0; render(true); await wait();
    out.box0 = !!one('#dock [data-in]');
    one('#dock [data-qpick]').click(); await wait(100);
    out.held = !!one('#dock [data-qundo]');
    const b = one('#dock [data-in]'); out.box = !!b;
    b.focus(); out.focus = document.activeElement === one('#dock [data-in]');
    const type = w => { const t = document.activeElement; if (!t || !t.matches('[data-in]')) return; t.value += w; t.dispatchEvent(new InputEvent('input', {bubbles: true, data: w, inputType: 'insertText'})) };
    await wait(); out.focus2 = document.activeElement === b;
    type('hello'); out.now = [one('#dock [data-in]') === b, document.activeElement === b, one('#dock [data-in]').value];
    for (let i = 0; i < 5; i++) { render(true); await wait(200) }
    const b2 = one('#dock [data-in]');
    out.value = b2 && b2.value; out.focusAfter = document.activeElement === b2; out.disabled = b2 && (b2.disabled || b2.readOnly);
    type(' there');
    out.value2 = one('#dock [data-in]').value; out.stillHeld = !!one('#dock [data-qundo]');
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
    html = html.replace('</body>', DRIVER.replace('ASK', json.dumps(ASK)) + '</body>', 1)
    f = tmp / 'type.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=600,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    eq((o.get('box0'), o.get('held'), o.get('box'), o.get('focus')), (True, True, True, True), 'an answer is held, and the box takes the focus')
    eq((o.get('value'), o.get('focusAfter'), o.get('disabled')), ('hello', True, False), 'the words land and stay over redraws in the hold')
    eq((o.get('value2'), o.get('stillHeld')), ('hello there', True), 'more typing lands too, the answer still held')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
