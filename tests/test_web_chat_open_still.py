"""B1021: opening an old chat, the chat's words stand still from their first paint on: a part of the message box's
dock that comes late (the task card, the model chip, from /live) does not push them up after they show.

    python3 tests/test_web_chat_open_still.py   (the real page in headless Chromium, 390px wide; skipped without it)

The session's own terminal (ttyd) is not run here: the stand-in over it, placed on the dock as the terminal is, shows
the chat's latest words. /live answers after the words have come, as it does from a real run.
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
    q = [{'id': f'B{i}', 'title': f'Task {i}', 'kind': 'B', 'state': 'queued'} for i in range(1, 4)]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Old chat', 'state': 'live'}], 'controls': U.controls(), 'queue': q, 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
const later = (ms, j) => new Promise(r => setTimeout(() => r({ok: true, status: 200, json: async () => j}), ms));
const ENTRIES = Array.from({length: 60}, (_, i) => ({id: 'e' + i, kind: i % 2 ? 'say' : 'you', text: 'Line ' + i + ' of an old chat'}));
window.fetch = async (u, o) => {
  u = String(u);
  if (u.includes('snapshot')) return later(0, JSON.parse(JSON.stringify(FAKE)));
  if (u.includes('feed/c1')) return later(150, {entries: ENTRIES, more: false});
  if (u.includes('live/c1')) return later(500, {status: 'idle', about: ['B1', 'B2', 'B3'], harness: true, tasks: []});
  return new Promise(() => {});
};
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {marks: []}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    render(true); await wait(50);
    open('c1');
    // as the session's frame comes up (feedUp), /live is asked: a stand-in frame, so liveLoad runs as with a real one
    setTimeout(() => { if (!FD.frame) FD.frame = document.createElement('div'); liveLoad() }, 300);
    const t0 = performance.now();
    while (performance.now() - t0 < 5500) {
      const st = document.getElementById('feedstand'), rows = st && !st.hidden && st.querySelectorAll('.standrows>div');
      const last = rows && rows.length ? rows[rows.length - 1] : null;
      const y = last ? Math.round(last.getBoundingClientRect().bottom) : null, dk = Math.round(document.querySelector('.dockwrap').getBoundingClientRect().top);
      const m = out.marks[out.marks.length - 1];
      if (!m || m.y !== y || m.dk !== dk) out.marks.push({t: Math.round(performance.now() - t0), y, dk, fd: getComputedStyle(document.querySelector('.main')).getPropertyValue('--feeddock'), card: !!document.querySelector('#dock .tcard')});
      await wait(16);
    }
    out.card = !!document.querySelector('#dock .tcard');
    out.min = !!document.querySelector('#dock [data-tshow]');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_open_still(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'open.html'
    f.write_text(html, encoding='utf-8')
    for width, height in ((390, 844), (1280, 900)):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=15000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        check(any(x['card'] for x in o['marks']), f'the task card came ({width}px)', o)
        check(not o.get('min'), f'B1077: the card does not minimize itself while the chat is open ({width}px)', o)
        shown = [x['y'] for x in o['marks'] if x['y'] is not None]
        docks = [x['dk'] for x in o['marks'] if x['y'] is not None and x['t'] < 3500]
        check(shown, f'the chat\'s words show ({width}px)', o)
        check(len(set(shown)) == 1, f'the chat\'s last line stays where it first showed ({width}px)', o['marks'])
        check(len(set(docks)) == 1, f'the dock under the words is whole when they first show: no part comes later ({width}px)', o['marks'])


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_open_still)]))
