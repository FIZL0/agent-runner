"""The run page: a pressed run control shows its result in the same frame (B851a, 033-control.logic.js).

    python3 tests/test_web_control_press.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from _check import check, eq, has, report

from agent_runner import web as W

DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8');
const logic = page.split('<script id="logic">')[1].split('</script>')[0];
const m = new Function(logic.replace(/if\(typeof module[^\n]*/g, '') + ';return {ctlWant, ctlSettle, ctlHold}')();
const snap = (o) => ({up: true, slots: 2, run: {paused: false, stopping: false, forced: false, state: 'Running'},
  card: ['slot_remove', 'slot_add', 'pause', 'stop'], shown: ['force', 'pause'], ...o});
const out = {};
const press = (key, s, at, n) => ({key, cid: 'c-' + key, at, n, want: m.ctlWant(key, s, n), say: key});
// a press of Pause: drawn at once
let s = snap(), held = [press('pause', s, 0)];
let h = m.ctlSettle(s, held, [{cid: 'c-pause', state: 'sending'}], 10); m.ctlHold(s, h.held);
out.now = {card: s.card, state: s.run.state, mark: s.run.mark, held: h.held.length};
// drawn again with no new snapshot: still held (the run's own values are kept)
h = m.ctlSettle(s, h.held, [], 20); m.ctlHold(s, h.held);
out.again = {held: h.held.length, card: s.card};
// a late snapshot that does not say it yet
s = {...s, ...snap()}; h = m.ctlSettle(s, h.held, [], 5000); m.ctlHold(s, h.held);
out.late = {held: h.held.length, state: s.run.state};
// one that agrees
s = {...s, ...snap({run: {paused: true, state: 'Paused'}, card: ['slot_remove', 'slot_add', 'go_on', 'stop']})};
h = m.ctlSettle(s, h.held, [], 6000); m.ctlHold(s, h.held);
out.agrees = {held: h.held.length, card: s.card, mark: s.run.mark || ''};
// a failure puts it back at once
s = snap(); held = [press('stop', s, 0)];
h = m.ctlSettle(s, held, [{cid: 'c-stop', state: 'failed'}], 10); m.ctlHold(s, h.held);
out.failed = {held: h.held.length, card: s.card, state: s.run.state};
// 15 s with no snapshot agreeing: what the run says, with an error
s = snap(); held = [press('force', s, 0)];
h = m.ctlSettle(s, held, [], 100); m.ctlHold(s, h.held); out.forced = {shown: s.shown, state: s.run.state};
s = {...s, ...snap()}; h = m.ctlSettle(s, h.held, [], 15000); m.ctlHold(s, h.held);
out.asks = {held: h.held.length, ask: h.ask};  // B1299b: first it asks for a fresh snapshot
s = {...s, ...snap()}; h = m.ctlSettle(s, h.held, [], 20000); m.ctlHold(s, h.held);
out.timeout = {held: h.held.length, err: h.err, shown: s.shown, state: s.run.state};
// slots
s = snap(); held = [press('slot_add', s, 0), press('slots_set', s, 0, '5')];
h = m.ctlSettle(s, held, [], 10); m.ctlHold(s, h.held); out.slots = s.slots;
out.down = m.ctlWant('pause', {up: false});
console.log(JSON.stringify(out));
"""


def test_control_press_b851a() -> None:
    if not shutil.which('node'):
        print('  (no node here: the run control test is skipped)')
        return
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'page.html').write_text(W.PAGE.read_text(encoding='utf-8'), encoding='utf-8')
        (Path(d) / 'd.js').write_text(DRIVER, encoding='utf-8')
        r = subprocess.run(['node', str(Path(d) / 'd.js'), str(Path(d) / 'page.html')], capture_output=True, text=True,
                           timeout=60)
    check(r.returncode == 0, 'node runs', r.stderr[-800:])
    o = json.loads(r.stdout)
    eq(o['now'], {'card': ['slot_remove', 'slot_add', 'go_on', 'stop'], 'state': 'Paused', 'mark': 'Pausing…',
                  'held': 1}, 'Pause turns into Go on at once, the pill says Paused, with a quiet mark')
    eq(o['again'], {'held': 1, 'card': ['slot_remove', 'slot_add', 'go_on', 'stop']}, 'a redraw keeps it')
    eq(o['late'], {'held': 1, 'state': 'Paused'}, 'an older snapshot does not undo it')
    eq(o['agrees'], {'held': 0, 'card': ['slot_remove', 'slot_add', 'go_on', 'stop'], 'mark': ''},
       'a snapshot that agrees ends the hold')
    eq(o['failed'], {'held': 0, 'card': ['slot_remove', 'slot_add', 'pause', 'stop'], 'state': 'Running'},
       'a failure puts it back at once')
    eq(o['forced'], {'shown': ['caps_on', 'pause'], 'state': 'Caps forced'}, 'Force turns into Caps back on')
    eq(o['asks'], {'held': 1, 'ask': True}, 'at 15 s it asks for a fresh snapshot before showing the old state')
    eq(o['timeout']['held'], 0, 'after 15 s the hold ends')
    eq([o['timeout']['shown'], o['timeout']['state']], [['force', 'pause'], 'Running'], 'and shows what the run says')
    has(o['timeout']['err'], 'has not shown', 'with a plain error')
    eq(o['slots'], 5, 'Slot +1 and Set slots change the count')
    eq(o['down'], None, 'nothing is held with no run up')


def test_wired_b851a() -> None:
    page = W.PAGE.read_text(encoding='utf-8')
    check('ctlHold(S.snap,S.held)' in page, 'obHide lays the presses over the snapshot')
    check('data-k="heldmark"' in page and 'data-k="heldErr"' in page, 'the Run card draws the mark and the error')


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.ACT = 'hang';
window.fetch = async (u, o) => {
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  if (String(u).includes('act') && window.ACT === 'fail') return {ok: true, status: 200, json: async () => ({ok: false, out: 'boom'})};
  if (String(u).includes('act') && window.ACT === 'ok') return {ok: true, status: 200, json: async () => ({ok: true})};
  return new Promise(() => {});
};
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

PAGE_DRIVER = r"""<script>
(async () => {
  const out = {steps: []}, wait = ms => new Promise(r => setTimeout(r, ms || 60));
  const card = () => document.querySelector('[data-k="run"]');
  const boxes = () => [...card().querySelectorAll('.btns[aria-label="Run controls"] button')].map(b => {
    const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]});
  const look = name => { const c = card(); out.steps.push({name, boxes: boxes(), ob: c.querySelectorAll('[data-k^="ob:"]').length,
    said: c.querySelector('[data-k="runsaid"]').dataset.v + ' ' + ((c.querySelector('[data-k="heldmark"]') || {}).textContent || ''), slots: c.querySelector('[data-k="slotsof"]').dataset.v,
    fail: c.querySelectorAll('[data-k="ctlfail"] [data-obretry]').length, pill: !document.getElementById('obbar').hidden,
    busy: c.querySelectorAll('.btn.busy').length}) };
  const press = async k => { card().querySelector(`[data-ctl="${k}"]`).click(); await wait() };
  const fresh = async o => { obChange(() => []); S.held = []; S.heldErr = ''; takeSnap({...JSON.parse(JSON.stringify(FAKE)), ...o}); render(true); await wait() };
  try {
    S.view = 'plan'; await fresh({});
    for (let i = 0; i < 100 && !(card() && card().querySelector('[data-k="runsaid"]')); i++) { render(true); await wait(100) }
    look('before');
    window.ACT = 'ok'; await press('pause'); look('pause sent');
    await fresh({run: {paused: true}, card: ['slot_remove', 'slot_add', 'go_on', 'stop', 'stop_now']}); look('paused');
    window.ACT = 'fail'; await press('go_on'); await wait(300); look('go on failed');
    window.ACT = 'hang'; await fresh({}); await press('slot_remove'); await press('slot_remove'); await press('slot_remove'); look('three slot presses');
    await fresh({run: {stopping: true}, card: ['slot_remove', 'slot_add', 'pause', 'stop_undo', 'stop_now']}); look('stopping');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def page_snapshot() -> dict:
    from agent_runner import ui_model as U
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [],
            'release_acts': [], 'releases': [], 'sessions': [], 'controls': U.controls(), 'queue': [], 'shelved': [],
            'slots': 5, 'run': {'paused': False, 'stopping': False, 'forced': False, 'state': 'Running'},
            'card': ['slot_remove', 'slot_add', 'pause', 'stop', 'stop_now'], 'shown': ['force', 'pause']}


def run_page(width: int) -> dict | None:
    import re
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return None
    html = W.page_html().decode()
    snap = json.dumps(page_snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', PAGE_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'run.html'
        f.write_text(html, encoding='utf-8')
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},844',
               f'--user-data-dir={Path(d) / "chrome"}', '--virtual-time-budget=15000', '--dump-dom', f.as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return None
    return json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))


def test_buttons_still_b1301() -> None:
    o = run_page(390)
    if o is None:
        return
    check('error' not in o, 'the driver runs to its end', o.get('error'))
    st = {s['name']: s for s in o['steps']}
    check('before' in st, 'the driver saw the Run card', o)
    if 'before' not in st:
        return
    first = st['before']['boxes']
    eq(len(first), 6, 'five run controls and More…')
    for s in o['steps']:
        eq(s['boxes'], first, f"every button keeps its box: {s['name']}")
        eq(s['ob'], 0, f"no outbox card on the Run card: {s['name']}")
        check(not s['pill'], f"no sending pill for a run control: {s['name']}", s)
    has(st['pause sent']['said'], 'Pausing', 'the state line says Pausing…')
    check(st['three slot presses']['busy'] >= 1, 'the pressed button has a busy mark', st['three slot presses'])
    eq(st['go on failed']['fail'], 1, 'a failure is one line with Retry under the buttons')
    has(st['three slot presses']['said'], '5 to 2 slots', 'the state line says 5 to 2 slots…')
    has(st['three slot presses']['slots'], 'of 2 slots', 'the slot count changes at once')


if __name__ == '__main__':
    raise SystemExit(report([test_control_press_b851a, test_wired_b851a, test_buttons_still_b1301]))
