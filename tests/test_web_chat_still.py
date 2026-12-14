"""B1021: an old chat opens still: its task card (from /live) stands in the dock from the first paint, as it was last seen,
and no later part (the /live answer, the card minimizing itself) moves the dock, so the session above it does not shift.

    python3 tests/test_web_chat_still.py        (the real page in headless Chromium, run twice as two visits; skipped without it)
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

LIVE = {'ok': True, 'tasks': [], 'about': ['F1', 'F2']}


def snapshot() -> dict:
    q = [{'id': 'F1', 'title': 'First task', 'state': 'queued'}, {'id': 'F2', 'title': 'Second task', 'state': 'queued'}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [{'name': 'c1', 'title': 'Chat', 'state': 'live', 'about': ['F1', 'F2']}], 'controls': U.controls(), 'queue': q, 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async (u, o) => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

# one visit: the chat opens with no /live yet, then /live comes, then the card's own time passes
DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s);
  const dock = () => { const d = one('#dock'); return d ? Math.round(d.getBoundingClientRect().top) : null };
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; FD.n = 'c1'; FD.shown = true; FD.foot = null; FD.whole = false; FD.frame = document.createElement('iframe');
    one('.main').classList.add('sess'); render(true); await wait(100);
    out.first = dock();
    FD.live = JSON.parse(JSON.stringify(LIVE)); if (typeof chatTaskKeep === 'function') chatTaskKeep('c1', FD.live); render(true); await wait(100);
    out.live = dock();
    await wait(4500); render(true); await wait(100);
    out.later = dock();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def visit(chrome: str, f: Path, tmp: Path, width: int = 600) -> dict | None:
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=20000']
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return None
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    return o


def test_page(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER.replace('LIVE', json.dumps(LIVE)) + '</body>', 1)
    f = tmp / 'still.html'
    f.write_text(html, encoding='utf-8')
    one = visit(chrome, f, tmp)
    if not one:
        return
    print('  dock top, first-ever visit:', one)
    eq(one['live'], one['first'], 'B1037: the first-ever visit: the card stands from the first paint (the snapshot names its tasks)')
    eq(one['later'], one['live'], 'B1077: the first-ever visit: the card does not fold while the chat is open (it comes back folded)')
    wide = visit(chrome, f, tmp / 'w', 1280)
    if wide:
        eq(wide['live'], wide['first'], 'B1037: first-ever visit at 1280 wide: no shift')
    two = visit(chrome, f, tmp)
    if not two:
        return
    print('  dock top, second visit:', two)
    eq(two['live'], two['first'], 'the chat opened again: its card stands from the first paint, so /live moves nothing')
    eq(two['later'], two['live'], 'and the card does not minimize itself later: it comes back as it was left')


# B1039: the terminal frame's swap into the history. A frame of the page's own origin stands in for ttyd: a term with the
# buffer and the rows xterm.js draws (17px rows, the screen's last lines being the transcript's), so the page reads it as it
# reads the real one. The driver opens the chat, lets the transcript come and the history get ready (see-through), then
# arms it (a touch) and leaves it again; at each step it reads where the screen's last word stands on the page.
SWAP_STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), SAID = JSON.parse(document.currentScript.dataset.past);
window.fetch = async (u, o) => { u = String(u);
  if (u.includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  if (u.includes('history/')) return {ok: true, status: 200, json: async () => ({ok: true, entries: SAID, before: '', since: 's1', more: false})};
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

SWAP_DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s), ROWS = 40, COLS = 60;
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; FD.n = 'c1'; FD.shown = true; FD.foot = undefined; FD.whole = false; FD.info = {ok: true};
    one('.main').classList.add('sess'); render(true);
    const said = pastLines(SAID.slice(-12), COLS).map(l => l.t);
    const lines = [...said, '', '─'.repeat(COLS), '❯ ', '─'.repeat(COLS), '  ? for shortcuts'];
    while (lines.length < ROWS) lines.push('');
    const f = document.createElement('iframe'); f.title = 'The session';
    f.srcdoc = '<!doctype html><body style="margin:0;background:#1f1e1d;color:#e8e6dc"><div class="xterm" style="padding:12px 14px"><div class="xterm-screen"><div class="xterm-rows" style="font:15px monospace">'
      + lines.map(t => '<div style="height:17px;line-height:17px;white-space:pre"><span>' + t.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</span></div>').join('') + '</div></div></div></body>';
    const loaded = new Promise(r => f.onload = r); FD.frame = f; $('feedframe').appendChild(f); await loaded;
    const w = f.contentWindow, el = w.document.querySelector('.xterm');
    w.term = {cols: COLS, rows: ROWS, options: {theme: {background: '#1f1e1d', foreground: '#e8e6dc'}}, modes: {mouseTrackingMode: 'none'}, element: el,
      buffer: {active: {baseY: 0, viewportY: 0, getLine: y => ({translateToString: () => lines[y] || '', getCell: () => ({isDim: () => false, isBgDefault: () => true})})}},
      onRender(fn) { this.draw = fn }};
    FD.up = true; feedUp(); feedDrawn(); render(true); await wait(100);
    const last = said.findLast(t => t.trim()), rowIn = box => [...box.querySelectorAll('div')].find(d => d.children.length < 2 && d.textContent.trimEnd() === last);
    const seen = () => { const r = rowIn(w.document.querySelector('.xterm-rows')), p = $('feedpast'), h = !p.hidden && HX.L.length ? rowIn($('pastrows')) : null;
      return {frame: Math.round((f.getBoundingClientRect().top + r.getBoundingClientRect().top) * 64) / 64, past: h ? Math.round(h.getBoundingClientRect().top * 64) / 64 : null,
        shows: p.hidden ? 'session' : getComputedStyle(p).opacity === '1' ? 'history' : 'see-through', st: HX.st} };
    out.first = seen();
    await wait(1500); out.ready = seen();
    pastArm(true); await wait(50); out.armed = seen();
    HX.touch = false; pastLive(); await wait(50); out.back = seen();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_swap(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the swap test is skipped)')
        return
    past = [{'kind': 'say', 'text': f'message {i}: what was said then, long enough to read'} for i in range(1, 61)]
    attr = lambda o: json.dumps(o).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    html = html.replace('<head>', '<head>' + SWAP_STUB.replace('<script>', f'<script data-snap="{attr(snapshot())}" data-past="{attr(past)}">', 1), 1)
    html = html.replace('</body>', SWAP_DRIVER + '</body>', 1)
    f = tmp / 'swap.html'
    f.write_text(html, encoding='utf-8')
    for width in (600, 1280):
        o = visit(chrome, f, tmp / f'swap{width}', width)
        if not o or 'error' in o:
            continue
        print(f'  the screen\'s last line, {width} wide:', o)
        eq((o['ready']['shows'], o['armed']['shows'], o['back']['shows']), ('see-through', 'history', 'see-through'), f'{width}: ready see-through, armed drawn, back see-through')
        eq([o[k]['frame'] for k in ('ready', 'armed', 'back')], [o['first']['frame']] * 3, f'B1039 {width}: the session does not move from the first paint on')
        eq((o['ready']['past'], o['armed']['past'], o['back']['past']), (o['first']['frame'],) * 3, f'B1039 {width}: the history\'s line stands on the session\'s, to the pixel')


# B1077a: a chat's first open on a phone: the stand-in (the transcript's last lines) gives way to the drawn terminal, whose
# screen holds more than the transcript (a tool's lines, the working line). The screen's last words stand where the
# stand-in's last line stood: nothing slides under the reader's eye.
# a phone: the page's TOUCH() is true (a coarse pointer), as on the person's phone
TOUCH_STUB = """<script>
const MM = window.matchMedia.bind(window);
window.matchMedia = q => /pointer:\\s*coarse/.test(q) ? {matches: true, media: q, addEventListener() {}, addListener() {}} : MM(q);
</script>"""

FIRST_DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30)), one = s => document.querySelector(s), ROWS = 40;
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.thread = 'c1'; FD.n = 'c1'; FD.shown = true; FD.foot = undefined; FD.whole = false; FD.info = {ok: true};
    S.feeds.c1 = {ok: true, at: Date.now(), entries: SAID};
    one('.main').classList.add('sess'); render(true); feedSkin(); await wait(300);
    const stand = $('feedstand'), sr = stand.querySelectorAll('.standrows>div');
    out.standShown = !stand.hidden && sr.length > 0;
    if (out.standShown) out.stand = Math.round(sr[sr.length - 1].getBoundingClientRect().top);
    // the terminal as the stand-in's sizes say it is (its columns, its row), so the same words wrap the same
    const c = standCells(feedSize(), getComputedStyle(stand).fontFamily, $('feed').clientWidth), COLS = c.cols, CELL = c.cell;
    const said = pastLines(SAID.slice(-(window.SHORT || 12)), COLS).map(l => l.t), end = said.findLast(t => t.trim());
    // the screen holds more than the transcript: a tool's lines and the working line, under the last message
    const lines = [...said, '', '⏺ Bash(ls -la tests)', '  ⎿  test_one.py', '     test_two.py', '     test_three.py', '', '✻ Working… (3s)', '', '─'.repeat(COLS), '❯ ', '─'.repeat(COLS), '  ⏵⏵ accept edits on · 2 shells'];
    if (lines.length > ROWS) lines.splice(0, lines.length - ROWS);
    while (lines.length < ROWS) lines.push('');
    const lastWords = lines.lastIndexOf(end);
    const f = document.createElement('iframe'); f.title = 'The session';
    f.srcdoc = '<!doctype html><body style="margin:0;background:#1f1e1d;color:#e8e6dc"><div class="xterm" style="padding:12px 14px"><div class="xterm-screen"><div class="xterm-rows" style="font:12px monospace">'
      + lines.map(t => '<div style="height:' + CELL + 'px;line-height:' + CELL + 'px;white-space:pre"><span>' + t.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</span></div>').join('') + '</div></div></div></body>';
    const loaded = new Promise(r => f.onload = r); FD.frame = f; $('feedframe').appendChild(f); await loaded;
    const w = f.contentWindow, el = w.document.querySelector('.xterm');
    w.term = {cols: COLS, rows: ROWS, options: {theme: {background: '#1f1e1d', foreground: '#e8e6dc'}}, modes: {mouseTrackingMode: 'none'}, element: el,
      buffer: {active: {type: 'normal', baseY: 0, viewportY: 0, getLine: y => ({translateToString: () => lines[y] || '', getCell: () => ({isDim: () => false, isBgDefault: () => true})})}},
      onRender(fn) { this.draw = fn }};
    const row = () => Math.round(f.getBoundingClientRect().top + w.document.querySelectorAll('.xterm-rows>div')[lastWords].getBoundingClientRect().top);
    FD.up = true; feedUp(); feedDrawn(); render(true); await wait(100);
    out.drawn = row(); out.standHidden = stand.hidden; out.dock = Math.round($('dock').getBoundingClientRect().top);
    await wait(1500); render(true); await wait(100);
    out.later = row();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_first_open(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the first-open test is skipped)')
        return
    past = [{'kind': 'say', 'text': f'message {i}: what was said then, long enough to read'} for i in range(1, 61)]
    attr = lambda o: json.dumps(o).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    html = html.replace('<head>', '<head>' + TOUCH_STUB + SWAP_STUB.replace('<script>', f'<script data-snap="{attr(snapshot())}" data-past="{attr(past)}">', 1), 1)
    for name, short in (('full', 0), ('short', 4)):
        f = tmp / f'first-{name}.html'
        f.write_text(html.replace('</body>', f'<script>window.SHORT = {short}</script>' + FIRST_DRIVER + '</body>', 1), encoding='utf-8')
        o = visit(chrome, f, tmp / f'first390{name}', 390)
        if not o or 'error' in o:
            continue
        print(f'  first open at 390, a {name} screen, the last words\' top:', o)
        check(o.get('standShown') and o.get('standHidden'), f'B1077a 390 {name}: the stand-in shows first, then gives way to the drawn terminal', o)
        eq(o.get('drawn'), o.get('stand'), f'B1077a 390 {name}: the drawn terminal\'s last words stand where the stand-in\'s last line stood')
        eq(o.get('later'), o.get('drawn'), f'B1077a 390 {name}: and they stay there')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_page), in_tmp(test_swap), in_tmp(test_first_open)]))
