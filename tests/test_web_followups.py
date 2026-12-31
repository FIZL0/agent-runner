"""F875: the Follow-ups list on Plan (agent_runner/page/078-plan-followups.*, web_followups.py, ui_model_followups.py).

    python3 tests/test_web_followups.py        (the page part runs the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import ui_model_followups as UF  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_followups as WF  # noqa: E402
from _web import in_tmp  # noqa: E402


def snapshot() -> dict:
    fu = [{'id': 'F7', 'title': 'Tidy the log line'}, {'id': 'C20', 'title': 'Rename a helper'}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'sessions': [], 'release_acts': [],
            'controls': U.controls(), 'releases': [], 'queue': [], 'shelved': [], 'scheduled': [], 'followups': fu}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), posts = [];
window.fetch = async (u, o) => {
  if (String(u).includes('act') && o && o.body) { const b = JSON.parse(o.body); if (!/_list$/.test(b.name)) posts.push([b.name, b.args]); return {ok: true, status: 200, json: async () => ({ok: true, out: 'said'})} }
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), $$ = s => [...document.querySelectorAll('#body ' + s)], one = s => document.querySelector('#body ' + s);
  try {
    document.getElementById('app').style.width = '390px';
    const fresh = () => { takeSnap(JSON.parse(JSON.stringify(FAKE))) };
    const rows = () => $$('[data-k^="fu:"]').map(e => e.dataset.k.slice(3));
    fresh(); goView('plan'); await wait();
    const fold = one('[data-workfold="sidefollowups"]');
    out.folded = [!!fold, fold && fold.textContent.trim(), rows()];
    fold.click(); await wait(100); out.open = [rows(), $$('[data-k="followups"] .btn').map(b => b.textContent.trim())];
    out.needs = document.querySelectorAll('[data-k^="need:F7"], [data-k^="need:C20"]').length;
    one('[data-fu="F7"][data-how="start"]').click(); await wait(100); out.start = [posts.pop(), rows()];
    FAKE.followups.shift(); FAKE.followups.push({id: 'B9', title: 'Another'}); fresh(); await wait();
    one('[data-fu="*"][data-how="all"]').click(); await wait(100); out.all = [posts.pop(), rows()];
    FAKE.followups = [{id: 'D3', title: 'Doc line'}]; fresh(); await wait();
    one('[data-fu="D3"][data-how="ask"]').click(); await wait(); one('[data-k="fu:D3"] [data-sure]').click(); await wait(100); out.drop = [posts.pop(), rows()];
    FAKE.followups = []; fresh(); await wait(); out.none = !one('[data-workfold="sidefollowups"]');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_rows(tmp: Path) -> None:
    ls = ['### Follow-ups', '- [ ] **F7** (follow-up, low) Tidy the log line | files: a', '- [ ] **F8** (follow-up, normal) Not held',
          '- [x] **F9** (follow-up, low) Done one', '- [ ] **C20** (follow-up, low) Rename a helper']
    eq([r['id'] for r in UF.followup_rows(ls, 'ask')], ['F7', 'C20'], 'the open low follow-ups, in plan order')
    eq(UF.followup_rows(ls, 'auto'), [], 'none unless followups = "ask"')


def test_actions(tmp: Path) -> None:
    got = []
    was = U.RUN[0]
    U.RUN[0] = lambda argv: (got.append(argv), (0, 'ok'))[1]
    try:
        check(U.act('followup_start', tid='F7')['ok'], 'Start runs')
        check(U.act('followups_start', ids=['F7', 'C20'])['ok'], 'Start all runs')
        eq(got, [['plan', 'edit', 'F7', '--pri', 'normal'], ['plan', 'edit', 'F7', '--pri', 'normal'], ['plan', 'edit', 'C20', '--pri', 'normal']], 'each moves to normal')
        n = len(got)
        check(not U.act('followup_start', tid='x; rm')['ok'], 'not a task id: refused')
        check(not U.act('followups_start', ids=[])['ok'], 'no ids: refused')
        eq(len(got), n, 'a refusal runs nothing')
    finally:
        U.RUN[0] = was
    check(WF.followup_start is U.ACTIONS['followup_start'], 'the actions are in U.ACTIONS')


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'fu.html'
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
    eq(o['folded'], [True, 'Follow-ups · 2', []], 'Plan: one collapsed list')
    eq(o['open'], [['F7', 'C20'], ['Start all', 'Start', 'Drop', 'Start', 'Drop']], 'opened: Start all and each row')
    eq(o['needs'], 0, 'never separate Needs you items')
    eq(o['start'], [['followup_start', {'tid': 'F7'}], ['C20']], 'Start sends and the row goes')
    eq(o['all'], [['followups_start', {'ids': ['C20', 'B9']}], []], 'Start all sends every id')
    eq(o['drop'], [['drop', {'tid': 'D3', 'why': 'not wanted: dropped from the Follow-ups list in the run app'}], []], 'Drop asks, then drops')
    eq(o['none'], True, 'none held: no list')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_rows), in_tmp(test_actions), in_tmp(test_page)]))
