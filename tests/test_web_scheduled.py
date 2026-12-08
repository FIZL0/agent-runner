"""F595: the Scheduled list on Home and Plan (agent_runner/page/078-plan-scheduled.*, agent_runner/web_scheduled.py).

    python3 tests/test_web_scheduled.py        (the real page at phone width, in headless Chromium; skipped without it)
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_scheduled as WS  # noqa: E402
from _web import in_tmp  # noqa: E402


def snapshot() -> dict:
    sch = [{'id': 'F7', 'title': 'Later one', 'date': '2099-12-09', 'when': 'Wed Dec 9 · in 9 days'},
           {'id': 'R20', 'title': 'Measure the context savings', 'date': '2099-12-03', 'when': 'Thu Dec 3 · in 3 days'}]  # not in order: the page sorts
    return {'up': True, 'project': 'p', 'boot': 'b', 'status': [], 'needs': [], 'concepts': [], 'log': [], 'sessions': [], 'release_acts': [],
            'controls': U.controls(), 'releases': [], 'queue': [], 'shelved': [], 'scheduled': sch}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), posts = []; let refuse = '';
window.fetch = async (u, o) => {
  if (String(u).includes('act') && o && o.body) { const b = JSON.parse(o.body); if (!/_list$/.test(b.name)) posts.push([b.name, b.args]); const j = refuse ? {ok: false, out: refuse} : {ok: true, out: 'said'}; return {ok: true, status: 200, json: async () => j} }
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
    const rows = () => $$('[data-k^="sched:"]').map(e => e.dataset.k.slice(6));
    const btn = (id, how) => one(`[data-sched="${id}"][data-how="${how}"]`);
    fresh(); goView('home'); await wait();
    out.home = [rows(), one('[data-k="schedwhen:R20"]').textContent, $$('[data-k="sched:R20"] .btn').map(b => b.textContent.trim())];
    out.fit = [document.getElementById('body').scrollWidth <= document.getElementById('body').clientWidth, $$('[data-k^="sched:"] .btn').every(b => b.offsetHeight >= 44)];
    goView('plan'); S.workJump = 'scheduled'; render(true); await wait(); out.plan = [rows(), !!document.querySelector('.workrail #workside-scheduled')];  // F691: in Work's right-hand column
    btn('R20', 'open').click(); await wait(); const i = one('[data-scheddate="R20"]'); out.picker = [!!i, i && i.value];
    i.value = '2099-12-20'; btn('R20', 'save').click(); await wait(100); out.dated = [posts.pop(), rows()];
    FAKE.scheduled[1].date = '2099-12-20'; fresh(); await wait(); out.back = rows();
    btn('F7', 'start').click(); await wait(100); out.start = [posts.pop(), rows()];
    FAKE.scheduled.shift(); fresh(); await wait();
    btn('R20', 'ask').click(); await wait(); out.sure = !!one('[data-k="sched:R20"] [data-sure]');
    one('[data-k="sched:R20"] [data-unsure]').click(); await wait(); out.unsure = [posts.length, !!one('[data-k="sched:R20"] [data-sure]')];
    refuse = 'no'; btn('R20', 'ask').click(); await wait(); one('[data-k="sched:R20"] [data-sure]').click(); await wait(100); out.refused = [posts.pop()[0], rows()];
    FAKE.scheduled = []; fresh(); goView('home'); await wait(); out.none = [rows(), document.body.innerText.includes('Scheduled')];
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_actions(tmp: Path) -> None:
    got = []
    was = U.RUN[0]
    U.RUN[0] = lambda argv: (got.append(argv), (0, 'ok'))[1]
    try:
        check(U.act('scheduled_start', tid='R20')['ok'], 'Start now runs')
        later = (dt.date.today() + dt.timedelta(days=3)).isoformat()
        check(U.act('scheduled_date', tid='R20', date=later)['ok'], 'Change date runs')
        eq([a[:3] for a in got], [['plan', 'unblock', 'R20'], ['plan', 'block', 'R20']], 'unblock, then a block')
        eq(got[1][3:5], ['--until', f'date:{later}'], 'the block waits for the new date')
        n = len(got)
        eq([U.act('scheduled_date', tid='R20', date=d)['ok'] for d in ('2001-01-01', '2099-02-30', 'soon', '')], [False] * 4, 'a past day or no day is refused')
        check(not U.act('scheduled_start', tid='x; rm')['ok'], 'not a task id: refused')
        eq(len(got), n, 'a refusal runs nothing')
    finally:
        U.RUN[0] = was
    check(WS.scheduled_start is U.ACTIONS['scheduled_start'], 'the actions are in U.ACTIONS')


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'sched.html'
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
    eq(o['home'], [['R20', 'F7'], 'Thu Dec 3 · in 3 days', ['Start now', 'Change date', 'Drop']], 'Home: soonest first, title and plain date, the three buttons')
    eq(o['fit'], [True, True], 'at 390px nothing goes sideways and fingers fit')
    eq(o['plan'], [['R20', 'F7'], True], 'Plan has its own Scheduled section (F691: in the right-hand column)')
    eq(o['picker'], [True, '2099-12-03'], 'Change date opens a date picker on its date')
    eq(o['dated'], [['scheduled_date', {'tid': 'R20', 'date': '2099-12-20'}], ['F7']], 'Save sends the date; the row waits for the snapshot')
    eq(o["back"], ["F7", "R20"], 'the snapshot with the new date draws it again')
    eq(o['start'], [['scheduled_start', {'tid': 'F7'}], ['R20']], 'Start now sends and the row goes')
    eq(o['sure'], True, 'Drop asks first')
    eq(o['unsure'], [0, False], 'No sends nothing')
    eq(o['refused'], ['drop', ['R20']], 'a refused drop leaves the row')
    eq(o['none'], [[], False], 'nothing scheduled: no section')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_actions), in_tmp(test_page)]))
