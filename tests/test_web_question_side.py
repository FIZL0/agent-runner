"""B1131: a decision card at phone width (390px) never scrolls sideways: buttons, a concept link, a plain link, one card or a row.

    python3 tests/test_web_question_side.py        (the real page at 390px, in headless Chromium; skipped without it)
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

OPTIONS = [{'name': 'Build the small one now', 'rec': True, 'why': 'It is quick and can grow later on.'},
           {'name': 'Build the full one', 'rec': False, 'why': 'Takes longer.'}]


def ask(qid: str, **more) -> dict:
    return {'id': qid, 'question': 'Which way should the decision card go, the small one or the full one, in this project?', 'options': OPTIONS, **more}


ASKS = {'page': ask('u1', page='https://claude.ai/public/artifacts/0123456789abcdef-0123-4567-89ab-cdef01234567'),
        'link': ask('u2', link='https://example.com/p/agent-runner/concept/K123'),
        'framed': ask('u4', page='https://claude.ai/public/artifacts/k1', frame='concept/K9'),
        'plain': ask('u3')}


def snapshot() -> dict:
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Chat', 'state': 'live'}], 'controls': U.controls(), 'queue': [], 'shelved': [], 'asks': ASKS}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  const still = () => document.getAnimations().forEach(a => { try { a.finish() } catch (e) {} });
  // every scroller in the dock: how many px it can scroll sideways (a row of cards is meant to)
  const side = () => [...document.querySelectorAll('#dock .qcard, #dock .qcard *')].filter(e => e.scrollWidth > e.clientWidth + 0 && getComputedStyle(e).overflowX !== 'visible' && getComputedStyle(e).overflowX !== 'clip')
    .filter(e => getComputedStyle(e).overflowX !== 'hidden').map(e => (e.className || e.tagName) + ':' + (e.scrollWidth - e.clientWidth));
  // the most any part of the card reaches past its inner right edge, in fractions of a px too
  const over = () => { const c = one('#dock .qcard'), r = c.getBoundingClientRect(), edge = r.left + c.clientLeft + c.clientWidth;
    return [...c.querySelectorAll('*')].reduce((m, e) => { const d = e.getBoundingClientRect().right - edge; return d > m.d ? {d, e: e.className || e.tagName} : m }, {d: 0, e: ''}) };
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; render(true); await wait();
    const put = a => { FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.live = {ok: true, ask: a, asks: Array.isArray(a) ? a : undefined, tasks: []}; one('.main').classList.add('sess'); QN.back = 0; QN.marked = 0; render(true) };
    for (const k of Object.keys(FAKE.asks)) { put(FAKE.asks[k]); await wait(); still(); out[k] = {card: !!one('#dock .qcard'), side: side(), over: over(), ox: getComputedStyle(one('#dock .qcard')).overflowX, page: document.documentElement.scrollWidth <= innerWidth} }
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
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'side.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    for k in ASKS:
        v = o.get(k) or {}
        check(v.get('card'), f'{k}: the card is drawn', v)
        check(v.get('side') == [] and v.get('page'), f'{k}: nothing in the card scrolls sideways at 390px', v)
        check(v.get('ox') == 'hidden', f'{k}: the card takes no sideways scroll by a finger (its up-and-down scroll made it auto)', v.get('ox'))
        check((v.get('over') or {}).get('d', 1) <= 0.01, f'{k}: no part of the card reaches past its inner edge, not even a fraction of a px', v.get('over'))


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
