"""B991: an opened task card or question card in a chat never runs past the screen: it scrolls inside itself.

    python3 tests/test_web_card_scroll.py        (the real page in headless Chromium, 390px wide; skipped without it)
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
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; render(true); await wait();
    const long = Array.from({length: 80}, (_, i) => `<p>Line ${i} of a long task text that runs on and on.</p>`).join('');
    for (const [k, cls] of [['task', 'card tcard'], ['question', 'card qcard']]) {
      const c = document.createElement('div'); c.className = cls; c.innerHTML = `<div class="row">Top</div>${long}<button class="btn">Last</button>`;
      const dock = one('#dock'); dock.hidden = false; dock.prepend(c); await wait();
      const r = c.getBoundingClientRect(), cs = getComputedStyle(c);
      c.scrollTop = c.scrollHeight; await wait();
      out[k] = {oy: cs.overflowY, tall: c.scrollHeight > c.clientHeight, fits: r.height <= innerHeight - 200, below: r.top >= one('#top').getBoundingClientRect().bottom - 1, end: Math.abs(c.scrollTop + c.clientHeight - c.scrollHeight) < 2};
      c.remove();
    }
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
    f = tmp / 'cards.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    for k in ('task', 'question'):
        eq((o.get(k) or {}).get('oy'), 'auto', f'the {k} card scrolls inside itself')
        check((o.get(k) or {}).get('tall'), f'the long {k} card is taller than its box', o.get(k))
        check((o.get(k) or {}).get('fits'), f'the {k} card leaves room for the header and the message box', o.get(k))
        check((o.get(k) or {}).get('below'), f'the {k} card\'s top is not under the header', o.get(k))
        check((o.get(k) or {}).get('end'), f'the {k} card scrolls to its end', o.get(k))


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
