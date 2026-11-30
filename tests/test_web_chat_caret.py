"""B929: a new chat reply or a decision arriving while the person types never moves the box's caret, selection or focus.

    python3 tests/test_web_chat_caret.py        (the real page in headless Chromium; skipped without it)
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
    FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.live = {ok: true, tasks: []}; one('.main').classList.add('sess'); QN.back = 0; render(true); await wait();
    const b = one('#dock [data-in]'); b.focus();
    b.value = 'hello world'; b.dispatchEvent(new InputEvent('input', {bubbles: true, data: 'hello world', inputType: 'insertText'})); await wait();
    const box = () => one('#dock [data-in]'), look = () => { const t = box(); return [t.value, t.selectionStart, t.selectionEnd, document.activeElement === t] };
    box().setSelectionRange(3, 5); out.before = look();
    const snap = JSON.parse(JSON.stringify(FAKE)); snap.at = 2; snap.sessions[0].title = 'Chat, a new reply'; takeSnap(snap); render(true); await wait(100);
    out.reply = look(); FD.live = {ok: true, ask: ASK, tasks: []}; render(true); await wait(100); out.asked = look();
    for (let i = 0; i < 3; i++) { render(true); await wait(50) }
    out.after = look();
    box().setSelectionRange(2, 2); store.set(DRAFT_KEY(boxKey()), 'hel'); render(true); await wait(100);
    out.stale = look();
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
    eq(o.get('before'), ['hello world', 3, 5, True], 'the words are typed, the caret mid-text')
    eq(o.get('reply'), ['hello world', 3, 5, True], 'a new reply keeps the words, the selection and the focus')
    eq(o.get('asked'), ['hello world', 3, 5, True], 'a decision keeps them too')
    eq(o.get('after'), ['hello world', 3, 5, True], 'and redraws after them')
    eq(o.get('stale'), ['hello world', 2, 2, True], 'a draft store behind the box never overwrites the box being typed in')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
