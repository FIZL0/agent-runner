#!/usr/bin/env python3
"""F466d: the Tools page's terminal: refused without the token or over plain http from another host, runs a command,
ends on idle and with 'End every terminal', and nothing typed is written anywhere (run.log included).

    python3 tests/test_tools_terminal.py        (a temp repo, real shells; a few seconds)
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from _check import check, eq, git, report

os.environ['AGENT_RUNNER_KEYRING'] = 'off'
from agent_runner import devices as D, state as S, tools_terminal as TT, web as W  # noqa: E402
from agent_runner import state as state_m

MARK = 'zq' + 'secret466d'  # never in this file's text as one word, so a search of the disk finds only a leak


def op(op_: str, **a) -> dict:
    return D.post(json.dumps({'op': op_, **a}).encode(), S.C)[1]


def read_until(tid: str, want: str, at: int = 0, wait: float = 20) -> tuple[str, int]:
    got, end = '', time.monotonic() + wait
    while time.monotonic() < end:
        j = op('term_read', id=tid, at=at)
        if not j.get('ok'):
            break
        got += j['data']
        at = j['at']
        if want in got:
            break
        time.sleep(0.1)
    return got, at


def test_runs(tmp: Path) -> None:
    print('opens in the project or home, runs a command, ends')
    j = op('term_open', where='project')
    check(j.get('ok') and j.get('id'), 'opens', j)
    eq(Path(j['cwd']).resolve(), S.C.root.resolve(), 'in the main checkout')
    op('term_send', id=j['id'], data='pwd; echo $((40+2))\n')
    got, _ = read_until(j['id'], '42')
    check('42' in got and str(S.C.root.resolve()) in got, 'its output comes back', got[-300:])
    op('term_send', id=j['id'], data=f'echo {MARK[:2]}""{MARK[2:]}\n')
    got, _ = read_until(j['id'], MARK)
    check(MARK in got, 'what is typed runs')
    h = op('term_open', where='home')
    eq(Path(h['cwd']), Path.home(), 'or in $HOME')
    was = TT._install
    TT._install = lambda: 'sudo apt install ttyd'
    try:
        g = op('term_open', where='home')
        eq((g.get('install'), g.get('frame')), ('sudo apt install ttyd', None), 'without ttyd: the box, and its install line')
        op('term_close', id=g['id'])
    finally:
        TT._install = was
    eq(D.page(S.C)['terminals'], 2, 'the page counts the open terminals')
    eq(op('term_close_all')['out'], '2 terminals ended', 'one button ends them all')
    eq(TT.count(), 0, 'none left')
    check(not op('term_read', id=j['id']).get('ok'), 'an ended terminal answers no more')
    print('nothing typed is written anywhere')
    leaks = []
    for d in (tmp, S.C.root):
        for f in d.rglob('*'):
            if f.is_file() and '.git' not in f.parts:
                try:
                    if MARK.encode() in f.read_bytes():
                        leaks.append(str(f))
                except OSError:
                    pass
    eq(leaks, [], 'not in run.log or any file')


def test_places(tmp: Path) -> None:
    print('F679: a tab opens in a task worktree, read from git; any other place is refused')
    wt = tmp / 'wtF1'
    git(S.C.root, 'worktree', 'add', '-q', '-b', 'task/F1', str(wt))
    j = op('term_places')
    eq([p['where'] for p in j.get('places', [])], ['project', 'home', 'task:F1'], 'project, home, each task')
    t = op('term_open', where='task:F1')
    check(t.get('ok'), 'opens', t)
    eq((Path(t['cwd']).resolve(), t.get('where')), (wt.resolve(), 'task:F1'), 'in its worktree')
    op('term_close', id=t['id'])
    check(not op('term_open', where='task:F9').get('ok'), 'a task with no worktree is refused')
    eq([o for o in TT.tool_options(['-t', 'fontFamily=mono']) if 'font' in o],
       ['fontFamily=' + TT.NERD_FONT + 'mono,monospace'], 'JetBrains Mono Nerd Font first')
    eq([o for o in TT.tool_options(['-t', 'fontFamily=ar-box,Menlo,monospace']) if 'font' in o],
       ['fontFamily=' + TT.NERD_FONT + 'Menlo,monospace'], 'F711: no ar-box, no quotes, ends in monospace')
    eq("'" in TT.NERD_FONT or '"' in TT.NERD_FONT, False, 'F711: no quotes reach ttyd')


PAGE_STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap); window.SENT = []; let n = 0;
window.fetch = async (u, o) => {
  if (String(u).includes('snapshot')) return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))};
  if (String(u).includes('tools') && o && o.body) { const b = JSON.parse(o.body); SENT.push(b); let j = {ok: true, out: ''};
    if (b.op === 'term_open') j = {ok: true, id: 'id' + (++n), out: 'open', where: b.where};
    if (b.op === 'term_places') j = {ok: true, places: [{where: 'project', label: 'Project'}, {where: 'home', label: 'Home'}, {where: 'task:F9', label: 'F9'}]};
    if (b.op === 'term_read') j = {ok: true, data: '', at: 0};
    return {ok: true, status: 200, json: async () => j} }
  return new Promise(() => {}) };
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

PAGE_DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 60)), one = s => document.querySelector(s);
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE))); await wait();
    await termClick({dataset: {tool: 'termopen', where: 'project'}}); await wait();
    const sh = one('#sheet'), r = {top: sh.offsetTop, height: sh.offsetHeight, width: sh.offsetWidth};
    out.rect = [r.top, r.height, r.width, innerHeight]; out.full = r.top <= 1 && r.height >= innerHeight - 2 && r.width >= innerWidth - 2;
    await wait(600); const p = sh.offsetParent.getBoundingClientRect(), k = one('.termkeys');
    out.box = [sh.offsetLeft, sh.offsetTop, sh.offsetWidth, sh.offsetHeight, Math.round(p.width), Math.round(p.height)];
    out.keys = k ? getComputedStyle(k).display : 'none'; out.anim = getComputedStyle(sh).animationName;
    out.round = getComputedStyle(sh).borderRadius;
    await termClick({dataset: {tool: 'termplaces'}}); await wait();
    out.places = [...document.querySelectorAll('#termplaces button')].map(b => b.textContent);
    await termClick(one('#termplaces [data-where="task:F9"]')); await wait();
    out.tabs = [...document.querySelectorAll('#termtabs .termtab')].map(b => b.textContent + (b.classList.contains('on') ? '*' : ''));
    out.shown = [...document.querySelectorAll('#termbody > *')].map(e => !e.hidden);
    await termClick({dataset: {tool: 'termmod', m: 'ctrl'}});
    out.pressed = one('[data-m="ctrl"]').getAttribute('aria-pressed');
    one('#termin').value = 'c'; await termClick({dataset: {tool: 'termenter'}}); await wait();
    await termClick({dataset: {tool: 'termkey', i: '0'}}); await wait();
    out.sent = SENT.filter(b => b.op === 'term_send').map(b => [b.id, b.data]);
    out.after = one('[data-m="ctrl"]').getAttribute('aria-pressed');
    await termClick({dataset: {tool: 'termclose'}}); await wait();
    out.left = [...document.querySelectorAll('#termtabs .termtab')].map(b => b.textContent);
    out.closed = SENT.filter(b => b.op === 'term_close').map(b => b.id);
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_page(tmp: Path) -> None:
    print('F679: the sheet fills the screen, a + opens a tab in a task worktree, Ctrl stays down for one key')
    import re
    import shutil
    import subprocess
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    snap = {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [],
            'release_acts': [], 'releases': [], 'sessions': [], 'queue': [], 'shelved': []}
    html = W.page_html().decode()
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    q = json.dumps(snap).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + PAGE_STUB.replace('<script>', f'<script data-snap="{q}">', 1), 1)
    html = html.replace('</body>', PAGE_DRIVER + '</body>', 1)
    f = tmp / 'term.html'
    f.write_text(html, encoding='utf-8')
    def run(size: str) -> dict:
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={size}',
                            f'--user-data-dir={tmp / ("chrome" + size)}', '--virtual-time-budget=15000', '--dump-dom', f.as_uri()],
                           capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page at {size}', r.stderr[-800:])
        return json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')) if m else {}
    print('F711: on a desk the terminal is the shared popup, 92% of the app, rounded, grown in; no key bar with a mouse')
    d = run('1280,800')
    check('error' not in d, 'to its end on a desk', d.get('error'))
    x, y, w, h, vw, vh = d.get('box') or [0] * 6
    check(0 < x < vw * .1 and 0 < y < vh * .1 and vw * .85 < w < vw and vh * .85 < h < vh, 'a large popup with room around it', d.get('box'))
    eq(d.get('anim'), 'popgrow', 'it grows in as the concept full page does')
    check(d.get('round') not in ('0px', None), 'rounded', d.get('round'))
    eq(d.get('keys'), 'none', 'the key bar is hidden where the pointer is a mouse')
    o = run('390,844')
    if not o:
        return
    check('error' not in o, 'to its end', o.get('error'))
    check(o.get('full'), 'the terminal fills the screen', o.get('rect'))
    eq(o.get('places'), ['Project', 'Home', 'F9'], '+ offers the project, home and each task worktree')
    eq(o.get('tabs'), ['Project', 'F9*'], 'a second tab, the new one shown')
    eq(o.get('shown'), [False, True], 'only its box shows')
    eq(o.get('pressed'), 'true', 'Ctrl stays down')
    eq(o.get('sent'), [['id2', '\x03\n'], ['id2', '\x1b']], 'Ctrl applies to the next key only, in the shown tab')
    eq(o.get('after'), 'false', 'and lets go')
    eq((o.get('left'), o.get('closed')), (['Project'], ['id2']), 'End ends the shown tab only')


def test_idle() -> None:
    print('ends on idle, or when its page stops asking')
    j = op('term_open', where='home')
    now = time.monotonic()
    eq(TT.sweep(now + 10), [], 'kept while in use')
    eq(TT.sweep(now + TT.GONE + 5), [j['id']], 'the tab closed: it ends')
    j = op('term_open', where='home')
    t = TT._terms[j['id']]
    t.seen = time.monotonic() + TT.IDLE  # the page still asks, but nothing is typed
    eq(TT.sweep(time.monotonic() + TT.IDLE + 5), [j['id']], '15 min with nothing typed: it ends')
    eq(TT.count(), 0, 'none left')


def test_rules() -> None:
    print('refused without the token, over plain http from another host, from another page')
    srv = W.serve('tok', 0, '127.0.0.1')
    port = srv.server_address[1]
    origin = f'http://127.0.0.1:{port}'

    def post(path: str, **h) -> tuple[int, dict]:
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
        c.request('POST', path, body=json.dumps({'op': 'term_open', 'where': 'home'}),
                  headers={'Content-Type': 'application/json', **{k.replace('_', '-'): v for k, v in h.items()}})
        r = c.getresponse()
        return r.status, json.loads(r.read() or b'{}')
    try:
        for path, h in (('/tools', dict(Origin=origin)), ('/tools?t=tok', dict(Origin='http://evil.example')),
                        ('/tools?t=tok', dict(Origin=origin, X_Forwarded_For='8.8.8.8')),
                        ('/tools?t=tok', dict(Host='box:80', Origin='http://box:80'))):
            eq((post(path, **h)[0], TT.count()), (403, 0), f'refused: {path} {h}')
        code, j = post('/tools?t=tok', Origin=origin)
        eq((code, j.get('ok'), TT.count()), (200, True, 1), 'the page on loopback may')
    finally:
        srv.stop()
        op('term_close_all')


def ws_frame(data: bytes, op_: int = 2) -> bytes:
    """One masked client frame (a short one)."""
    mask = b'\x01\x02\x03\x04'
    head = bytes([0x80 | op_, 0x80 | len(data)]) if len(data) < 126 else \
        bytes([0x80 | op_, 0x80 | 126]) + len(data).to_bytes(2, 'big')
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data))


def test_frames() -> None:
    print('F538: only ttyd input counts as typing, not a resize or a pong')
    f = TT._Frames()
    eq(f.feed(ws_frame(b'1{"columns":80}')), False, 'a resize')
    eq(f.feed(ws_frame(b'', 10)), False, 'a pong')
    whole = ws_frame(b'0ls\r') + ws_frame(b'x' * 300)
    eq((f.feed(whole[:3]), f.feed(whole[3:])), (False, True), 'input, split anywhere')
    eq(f.feed(ws_frame(b'1' + b'y' * 200)), False, 'a long frame after it is read whole')
    eq(f.buf, bytearray(), 'nothing left over')


def test_windows() -> None:
    """B976: on Windows the plain pty terminal is refused in plain words, never a crash on pty or /dev/null."""
    real = TT.os.name
    TT.os.name = 'nt'
    try:
        try:
            TT._spawn(Path.home())
            check(False, 'Windows: the plain terminal is refused')
        except D.Refused as e:
            check('not offered on Windows' in str(e), 'Windows: the refusal says so plainly', str(e))
    finally:
        TT.os.name = real


def test_ttyd() -> None:
    print('F538: with ttyd, the sheet frames its page, and the shell is a full terminal')
    if not TT.ttyd():
        print('  skipped: no ttyd here')
        return
    import base64
    import socket
    srv = W.serve('tok', 0, '127.0.0.1')
    port = srv.server_address[1]
    try:
        j = op('term_open', where='project')
        check(j.get('ok') and j.get('frame') == f"tool-{j.get('id')}", 'it opens a frame', j)
        base = f"/t/tok/{j['frame']}/"

        def get(path: str, **h) -> tuple[int, bytes]:
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
            c.request('GET', path, headers={k.replace('_', '-'): v for k, v in h.items()})
            r = c.getresponse()
            return r.status, r.read()
        code, page = get(base)
        check(code == 200 and b'<html' in page.lower() and b'no-referrer' in page, "ttyd's page, through the run app",
              (code, page[:200]))
        eq(get(f"/t/bad/{j['frame']}/")[0], 403, 'refused with a wrong key')
        eq(get(base, X_Forwarded_For='8.8.8.8')[0], 403, 'refused over plain http from another host')
        eq(get('/t/tok/tool-nope/')[0], 404, 'an unknown terminal is not there')
        t = TT._terms[j['id']]
        c = http.client.HTTPConnection('127.0.0.1', t.port, timeout=10)
        c.request('GET', f"/{j['frame']}/")
        eq(c.getresponse().status, 401, 'its own port asks for a login only the run app has')
        c.close()
        token = json.loads(get(base + 'token')[1])['token']
        s = socket.create_connection(('127.0.0.1', port), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        s.sendall((f'GET {base}ws HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                   f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: tty\r\n'
                   f'Origin: http://127.0.0.1:{port}\r\n\r\n').encode())
        typed = t.typed
        # B1100: as a browser does, type nothing before ttyd's 101 is back: a first frame that comes along with the
        # upgrade request can reach ttyd in the same read, and it then closes the WebSocket at once.
        got, end = b'', time.monotonic() + 60
        while b'\r\n\r\n' not in got and time.monotonic() < end:
            d = s.recv(65536)
            if not d:
                break
            got += d
        s.sendall(ws_frame(json.dumps({'AuthToken': token, 'columns': 100, 'rows': 30}).encode()))
        # Under load the shell may not read yet when the line is typed (it can be lost
        # to its start-up): type it again every few seconds until its answer shows.
        s.settimeout(1)
        again = 0.0

        def shown(raw: bytes) -> bytes:
            # The shell's output, joined from ttyd's frames: under load an answer comes
            # in several frames, and their headers would split it in the raw bytes.
            i, out = raw.find(b'\r\n\r\n'), b''
            if i < 0:
                return out
            i += 4
            while i + 2 <= len(raw):
                n, h = raw[i + 1] & 0x7f, 2
                if n == 126:
                    n, h = int.from_bytes(raw[i + 2:i + 4], 'big'), 4
                elif n == 127:
                    n, h = int.from_bytes(raw[i + 2:i + 10], 'big'), 10
                if i + h + n > len(raw):
                    break
                p = raw[i + h:i + h + n]
                out += p[1:] if p[:1] == b'0' else b''
                i += h + n
            return out
        while b'xterm-256color 42' not in shown(got) and time.monotonic() < end:
            if time.monotonic() >= again:
                s.sendall(ws_frame(b'0echo $TERM $((6*7))\r'))
                again = time.monotonic() + 3
            try:
                d = s.recv(65536)
            except socket.timeout:
                continue
            if not d:
                break
            got += d
        check(b'101' in got[:20] and b'xterm-256color 42' in shown(got), 'a shell with colours runs what is typed',
              got[-300:])
        check(t.typed > typed and t.conns == 1, 'typing counted, the page seen')
        eq(TT.sweep(time.monotonic() + TT.GONE + 5), [], 'kept while its page is open')
        s.close()
        end = time.monotonic() + 10
        while t.conns and time.monotonic() < end:
            time.sleep(0.05)
        eq(TT.sweep(time.monotonic() + TT.IDLE + 5), [j['id']], '15 min with nothing typed: it ends')
        end = time.monotonic() + 10
        while t.proc.poll() is None and time.monotonic() < end:
            time.sleep(0.1)
        check(t.proc.poll() is not None, 'its ttyd is gone')
        op('term_open', where='home')
        eq(op('term_close_all')['out'], '1 terminal ended', 'End every terminal ends one too')
    finally:
        srv.stop()
        op('term_close_all')


def test_why(tmp: Path) -> None:
    print('B1144: a terminal that could not open or has ended says why, not a bare reconnect')
    if not TT.ttyd():
        print('  skipped: no ttyd here')
        return
    has = TT.ttyd
    bad = tmp / 'badttyd'
    bad.write_text('#!/bin/sh\necho "ERROR on_lws: bind failed on port" >&2\nexit 3\n', encoding='utf-8')
    bad.chmod(0o755)
    TT.ttyd = lambda: str(bad)
    try:
        j = op('term_open', where='project')
    finally:
        TT.ttyd = has
    check(not j.get('ok') and 'exit 3' in j.get('out', '') and 'bind failed' in j.get('out', ''),
          'ttyd that ends at once: its exit code and error are said', j)
    srv = W.serve('tok', 0, '127.0.0.1')
    port = srv.server_address[1]
    try:
        j = op('term_open', where='project')
        check(j.get('ok'), 'opens', j)
        t = TT._terms[j['id']]
        eq(TT._answers(t.port, j['id'], t.auth), True, "said open only once ttyd serves its page")
        eq(TT.sweep(time.monotonic() + TT.GONE + 5), [j['id']], 'no page connected: swept')
        r = op('term_read', id=j['id'])
        check(not r.get('ok') and 'no page was connected' in r.get('out', ''), 'the panel is told why', r)
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        c.request('GET', f"/t/tok/{j['frame']}/")
        resp = c.getresponse()
        body = resp.read()
        check(resp.status == 404 and b'no page was connected' in body, 'its frame says why too', body)
        j = op('term_open', where='project')
        t = TT._terms[j['id']]
        t.proc.kill()
        t.proc.wait()
        r = op('term_read', id=j['id'])
        check(r.get('ok') and r.get('ended') and 'ttyd ended (exit' in r.get('out', ''), 'ttyd killed: said', r)
        op('term_close', id=j['id'])
    finally:
        srv.stop()


def main() -> int:
    if os.name != 'posix':
        print('the box and the shell checks are POSIX only (a Windows shell speaks cmd)')
        return report([test_frames])
    with tempfile.TemporaryDirectory() as tmp_:
        tmp = Path(tmp_).resolve()
        os.environ['AGENT_RUNNER_DEVICES'] = str(tmp / 'state')
        os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'homecfg')
        repo = tmp / 'proj'
        (repo / 'plan').mkdir(parents=True)
        git(repo, 'init', '-q', '-b', 'main')
        (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **T1** x | files: a.py\n', encoding='utf-8')
        (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
        (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'start')
        state_m.init(repo)
        try:
            has = TT.ttyd

            def boxed() -> None:
                TT.ttyd = lambda: ''  # the box, as without ttyd
                try:
                    test_runs(tmp)
                    test_places(tmp)
                    test_idle()
                    test_rules()
                finally:
                    TT.ttyd = has
            return report([boxed, test_frames, test_windows, test_ttyd, lambda: test_why(tmp), lambda: test_page(tmp)])
        finally:
            TT.op_close_all({}, None)


if __name__ == '__main__':
    sys.exit(main())
