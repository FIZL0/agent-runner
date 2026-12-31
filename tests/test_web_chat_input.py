"""B1363: the chat's box keeps iOS autocorrect: while it is typed in, a render (live updates, a new reply, a title)
keeps the very same textarea and never touches it from script (no .value, no setSelectionRange, no focus()).
WebKit ends the word being corrected, and its suggestions, at any script edit of the box's value or selection.

    python3 tests/test_web_chat_input.py        (the real page in headless Chromium; skipped without it)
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
const MM = window.matchMedia.bind(window); window.matchMedia = q => q === '(pointer:coarse)' ? {matches: true, addEventListener() {}, addListener() {}} : MM(q);
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {touched: []}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; render(true); await wait();
    FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.live = {ok: true, tasks: []}; one('.main').classList.add('sess'); render(true); await wait();
    const b = one('#dock [data-in]'); b.focus();
    b.value = 'helo wor'; b.dispatchEvent(new InputEvent('input', {bubbles: true, data: 'helo wor', inputType: 'insertText'})); await wait();
    const P = HTMLTextAreaElement.prototype, d = Object.getOwnPropertyDescriptor(P, 'value'), ssr = P.setSelectionRange, foc = HTMLElement.prototype.focus;
    let on = true; const mark = (t, w) => { if (on && t === b && document.activeElement === b) out.touched.push(w) };
    Object.defineProperty(P, 'value', {configurable: true, get() { return d.get.call(this) }, set(v) { mark(this, 'value'); d.set.call(this, v) }});
    P.setSelectionRange = function (...a) { mark(this, 'setSelectionRange'); return ssr.apply(this, a) };
    HTMLElement.prototype.focus = function (...a) { mark(this, 'focus'); return foc.apply(this, a) };
    for (let i = 0; i < 3; i++) { const s = JSON.parse(JSON.stringify(FAKE)); s.at = 2 + i; s.sessions[0].title = 'Chat ' + i; takeSnap(s); render(true); await wait(60) }
    FD.live = {ok: true, tasks: [], queued: 1}; render(true); await wait(60); render(); await wait(60);
    on = false;
    out.same = one('#dock [data-in]') === b; out.focused = document.activeElement === b; out.text = b.value;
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
    f = tmp / 'input.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    check(o.get('same'), 'the box typed in is the same element after the renders')
    check(o.get('focused'), 'and keeps the focus')
    eq(o.get('text'), 'helo wor', 'and the typed words')
    eq(o.get('touched'), [], 'no script sets its value, selection or focus while it is typed in (iOS autocorrect ends at any)')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
