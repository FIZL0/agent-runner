"""F808: Wait for… shows on every queued row no run has started (agent_runner/page/072-plan-menu.js):
a held release, a release waiting on tasks, a plain queued release, a task already blocked by --after;
not a parked row, a row on the person, nor a running one.

    python3 tests/test_plan_menu.py        (the real page in headless Chromium; skipped without it)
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

MENU = ['menu_hold', 'menu_top', 'menu_remove']


def rel(i: str, state: str, waits=()) -> dict:
    return {'id': i, 'title': f'Release {i}', 'state': state, 'words': state, 'waits': [{'id': w, 'title': w} for w in waits],
            'note': '', 'placeholder': False, 'everything': False}


def snapshot() -> dict:
    t = lambda i, **k: {'id': i, 'title': f'Task {i}', 'state': 'ready', 'section': 'Next', 'acts': [],  # noqa: E731
                        'menu': MENU, 'grip': True, 'after': [], 'after_title': '', 'blocked': False, **k}
    vh, vw, vq, vb = rel('V1', 'held'), rel('V2', 'waits', ['F1']), rel('V3', 'next'), rel('V4', 'blocked')
    return {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'sessions': [],
            'release_acts': [], 'controls': U.controls(), 'releases': [vh, vw, vq, vb],
            'queue': [t('F1'), t('F2', blocked=True, state='after', after=['F1'], after_title='F1 Task F1', menu=[]),
                      t('V1', release=vh, held=True, state='held', menu=[]), t('V2', release=vw), t('V3', release=vq, menu=[]),
                      t('D6', state='blocked', blocked=True), t('V4', release=vb), t('F3', state='running s1 2m', menu=[]),
                      t('P8', state='parked', section='Parked', menu=[], grip=False)],
            'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), posts = [];
window.fetch = async (u, o) => {
  if (String(u).includes('act') && o && o.body) { const b = JSON.parse(o.body); posts.push([b.name, b.args]); return {ok: true, status: 200, json: async () => ({ok: true, out: 'said'})} }
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE))); goView('plan'); await wait();
    const has = id => { const d = one(`[data-planmenu="${id}"]`); if (!d) return false; d.click(); const b = !!one('[data-waitset]'); S.planMenu = ''; render(true); return b };
    out.shown = Object.fromEntries(['F1', 'F2', 'V1', 'V2', 'V3', 'D6', 'V4', 'F3', 'P8'].map(id => [id, has(id)]));
    const set = async (id, picks) => { one(`[data-planmenu="${id}"]`).click(); one('[data-waitset]').click();
      for (const p of picks) one(`[data-waitpick="${p}"]`).click(); one('[data-waitdone]').click(); await wait(100) };
    await set('V1', ['F1']); await set('F2', ['F3']); await set('V3', ['F1']);
    out.sent = posts.filter(p => p[0] === 'set_waits').map(p => p[1]);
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
    f = tmp / 'menu.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=600,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=15000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    if 'error' in o:
        return
    eq(o['shown'], {'F1': True, 'F2': True, 'V1': True, 'V2': True, 'V3': True, 'D6': False, 'V4': False, 'F3': False, 'P8': False},
       'Wait for… on a task, one blocked by --after, a held, waiting or queued release; not on the person, running or parked')
    eq(o['sent'], [{'tid': 'V1', 'ids': ['F1']}, {'tid': 'F2', 'ids': ['F1', 'F3']}, {'tid': 'V3', 'ids': ['F1']}],
       'Done sends what it waits for (after:)')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page)]))
