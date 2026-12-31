"""T218: a scripted agent session, served through a real ttyd into the real run page, opened in headless Chromium.

A chat placement bug (B1244: the session's last line under the dock's chips at its end) needs the whole chain: the run
page, its feed frame, session_frame's head in ttyd's page and the tunnel to ttyd. `shoot` builds that chain with no run:

- ttyd runs `sh` on a script that prints `lines`, then stays (the session has ended its turn and waits);
- a small server answers the run page (its snapshot stubbed: one live chat, `c1`), `terminal/c1`, `feed/c1`, and
  /t/TOKEN/c1/... through `session_frame.frame` (the same page and tunnel the run serves);
- Chromium opens the chat at `width`, takes a screenshot, and a probe in the page measures where the session's last
  drawn line stands against the dock (#dock) and its chips row.

    from _session_shot import shoot
    got = shoot(390, ['hello', '✻ Sautéed for 54s · done'], Path('/tmp/s.png'))
    got['last'], got['lastBottom'], got['dockTop'], got['chipsTop'], got['shot']

Returns {'skip': why} when ttyd or Chromium is missing, else the probe's numbers (px in the page) and 'shot' (the PNG's
path, or None when Chromium wrote none)."""
from __future__ import annotations

import json
import re
import shlex
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import session_frame  # noqa: E402
from agent_runner import web_snapshot  # noqa: E402

TOKEN = 'shot'
NAME = 'c1'

STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap), REAL = window.fetch.bind(window);
window.fetch = (u, o) => /snapshot/.test(String(u)) ? Promise.resolve({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))})
  : /(^|\\/)(terminal|feed)\\//.test(String(u)) ? REAL(u, o) : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

# opens the chat, waits for the frame's first whole draw, then writes what it measured in <pre id="shotout">
PROBE = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms));try{
takeSnap(JSON.parse(JSON.stringify(FAKE)));render(true);await wait(300);open('__NAME__');
for(let i=0;i<__WAIT__&&!FD.drawn;i++)await wait(100);__PRE__;await wait(__SETTLE__);
out.drawn=FD.drawn;out.up=FD.up;out.winH=innerHeight;out.winW=innerWidth;
const f=FD.frame, fr=f&&f.getBoundingClientRect(), d=f&&f.contentDocument;
const rows=d?[...d.querySelectorAll('.xterm-rows>div')]:[], vis=rows.filter(r=>r.textContent.trim());
const last=vis[vis.length-1];
if(last){const b=last.getBoundingClientRect();out.last=last.textContent.trim();out.lastTop=fr.top+b.top;out.lastBottom=fr.top+b.bottom}
out.rows=vis.slice(-10).map(r=>{const b=r.getBoundingClientRect();return [r.textContent.trim(),Math.round(fr.top+b.top),Math.round(fr.top+b.bottom)]});
out.frameBottom=fr&&fr.bottom;const qb=$('feedqueued');out.band=!!(qb&&!qb.hidden&&qb.textContent.trim());out.ownQueued=!!(FD.foot&&FD.foot.queued);
const dock=$('dock'), chips=dock&&dock.querySelector('.schips,.chips');
if(dock){const b=dock.getBoundingClientRect();out.dockTop=b.top;out.dockBottom=b.bottom}
if(chips){const b=chips.getBoundingClientRect();out.chipsTop=b.top;out.chipsBottom=b.bottom;out.chips=chips.textContent.trim()}
}catch(e){out.error=String(e.stack||e)}
const p=document.createElement('pre');p.id='shotout';p.style.display='none';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def snapshot(model: str = '') -> dict:
    """One live chat, and the run's controls (so the dock has its chips row)."""
    from agent_runner import ui_model as U
    from agent_runner import control_misc
    control_misc.prune_notes = lambda: None  # B1323: no run here, so no notes folder to tidy
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [],
            'release_acts': [], 'releases': [], 'queue': [], 'shelved': [], 'asks': {}, 'controls': U.controls(),
            'sessions': [{'name': NAME, 'title': 'Chat', 'state': 'live', **({'model': model} if model else {})}]}


def chrome() -> str | None:
    return next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)


def free_port() -> int:
    with socket.create_server(('127.0.0.1', 0)) as s:
        return s.getsockname()[1]


def page(wait_ms: int, settle_ms: int = 800, pre: str = '', model: str = '') -> bytes:
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', web_snapshot.page_html().decode())
    snap = json.dumps(snapshot(model)).replace('&', '&amp;').replace('"', '&quot;')
    stub = STUB.replace('<script>', f'<script data-snap="{snap}">', 1)
    probe = PROBE.replace('__NAME__', NAME).replace('__WAIT__', str(wait_ms // 100)).replace('__SETTLE__', str(settle_ms)).replace('__PRE__', pre or '0')
    return html.replace('<head>', '<head>' + stub, 1).replace('</body>', probe + '</body>', 1).encode()


class Serve:
    """The run page's part of the chain, on a free port of its own; ttyd behind it on another."""

    def __init__(self, ttyd_port: int, wait_ms: int, settle_ms: int = 800, pre: str = '', model: str = ''):
        app = page(wait_ms, settle_ms, pre, model)

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, body, ctype='application/json; charset=utf-8'):
                data = body.encode() if isinstance(body, str) else body
                self.send_response(code)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                path = urlsplit(self.path).path
                if path in ('/', '/index.html'):
                    return self.send(200, app, 'text/html; charset=utf-8')
                if path == f'/terminal/{NAME}':
                    return self.send(200, json.dumps({'ok': True, 'port': 0, 'path': f'/t/{TOKEN}/{NAME}/', 'look': 'dark'}))
                if path == f'/feed/{NAME}':
                    return self.send(200, json.dumps({'entries': [], 'out': ''}))
                if path.startswith(f'/t/{TOKEN}/{NAME}/'):
                    q = urlsplit(self.path).query
                    return session_frame.frame(self, ttyd_port, path + (f'?{q}' if q else ''), NAME, 'dark')
                self.send(404, '{}')

        self.http = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.http.daemon_threads = True
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()


def _drive(chromium: str, url: str, width: int, height: int, png: Path, tmp: Path, wait_ms: int) -> dict:
    """Chromium through its DevTools (agent_runner.shot's Tab): the window set to exactly `width` (a plain headless
    window is at least 500 wide), the page given real time for its socket, the probe's answer read, then the shot."""
    import base64
    from agent_runner import shot
    proc = subprocess.Popen([chromium, *shot.flags(width, height, False), f'--user-data-dir={tmp / "prof"}',
                             '--remote-debugging-port=0', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tab = None
    try:
        port = shot.devtools_port(str(tmp / 'prof'), proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            pages = [t for t in json.load(r) if t.get('type') == 'page']
        tab = shot.Tab(pages[0]['webSocketDebuggerUrl'])
        tab.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=False)
        tab.call('Page.navigate', url=url)
        end, said = time.monotonic() + wait_ms / 1000 + 20, None
        while time.monotonic() < end and not said:
            time.sleep(0.3)
            try:
                said = tab.eval("(document.getElementById('shotout')||{}).textContent||''")
            except OSError:
                pass
        got = json.loads(said) if said else {'error': 'the probe did not answer in time'}
        png.parent.mkdir(parents=True, exist_ok=True)
        png.write_bytes(base64.b64decode(tab.call('Page.captureScreenshot', format='png').get('data', '')))
        got['shot'] = str(png) if png.exists() and png.stat().st_size else None
        return got
    finally:
        if tab:
            tab.close()
        proc.kill()
        proc.wait(timeout=10)


RULE = '{RULE}'  # in a line of `shoot`: a rule as wide as the session's terminal, as the agent CLI draws round its prompt


def session_script(lines: list[str]) -> str:
    """The sh script of the scripted session: no echo (the frame types its activity mark), `lines` printed (RULE made as
    wide as the terminal), the last one with no line end, as a prompt's footer has none; then it waits."""
    out = ['stty -echo', 'sleep 0.3', "cols=$(stty size | cut -d' ' -f2)", 'rule=$(printf "%${cols}s" "" | sed "s/ /─/g")']
    for i, x in enumerate(lines):
        end = '' if i == len(lines) - 1 else '\\r\\n'
        if x == RULE:
            out.append(f'printf "%s{end}" "$rule"')
        else:
            out.append(f'printf "%s{end}" {shlex.quote(x)}')
    return '\n'.join(out + ['exec sleep 600']) + '\n'


def claude_end(n: int = 40) -> list[str]:
    """A Claude Code screen at a turn's end (B1244's): its answer, the 'done' line, the prompt between rules, the footer."""
    return ([f'  answer line {i}' for i in range(n)] + ['', '✻ Sautéed for 54s · done', '', RULE, '❯ ', RULE,
            '  ⏵⏵ bypass permissions on (shift+tab to cycle) · ← 2 agents'])


def claude_cmd(prompt: str = 'Reply with exactly the word: ready') -> list[str] | None:
    """A real Claude Code session (T237): interactive, one short prompt, run in this repo's folder (a scratch folder
    would stop on Claude Code's 'Trust this folder?' screen); None with no claude."""
    exe = shutil.which('claude')
    if not exe:
        return None
    work = str(Path(__file__).resolve().parent.parent)
    # the tests' own CLAUDE_CONFIG_DIR is a bare scratch one (onboarding, no login): the real session takes the person's
    return ['env', '-u', 'CLAUDE_CONFIG_DIR', 'sh', '-c', f'cd {shlex.quote(work)} && exec {shlex.quote(exe)} {shlex.quote(prompt)}']


E = '\x1b'


def provider_screens() -> dict[str, dict]:
    """T277: recorded screens of each provider's chat session, as its agent CLI (or the runner's harness loop) leaves
    them: 'end' at a turn's end (its last line 'done'), 'queued' while it works with two messages queued. 'model' is
    what the run page's model chip says ('' for Claude Code, which has its own chips), 'own' whether the session draws
    queued messages itself (only Claude Code does: B1323), so the page draws its queued band for the others."""
    story = [f'  answer line {i}' for i in range(30)]
    q1, q2 = 'first queued message', 'second queued message'
    harness_end = story + ['', '• done · 3 tool calls · 12s', '', '› ']
    harness_busy = story + ['', '• working · 4s', '', '› ']
    return {
        'claude': {'model': '', 'own': True, 'end': claude_end(30),
                   'queued': story + ['', f'{E}[48;5;236m❯ {q1}{E}[49m', '', f'{E}[48;5;236m❯ {q2}{E}[49m',
                                      '  ⎿  Queued · ctrl+x ctrl+s to send now', RULE,
                                      f'❯\u00a0{E}[2mPress up to edit queued messages{E}[0m', RULE,
                                      '  ⏵⏵ auto mode on (shift+tab to cycle) · esc to interrupt']},
        'codex': {'model': 'Codex · gpt-5', 'own': False, 'end': harness_end, 'queued': harness_busy},
        'copilot': {'model': 'GitHub Copilot · gpt-4.1', 'own': False,
                    'end': story + ['', '✓ done', '', '> '], 'queued': story + ['', '◉ Thinking…', '', '> ']},
        'gemini': {'model': 'Gemini · gemini-2.5-pro', 'own': False, 'end': harness_end, 'queued': harness_busy},
        'antigravity': {'model': 'antigravity · default', 'own': False,
                        'end': story + ['', '✦ done', RULE, '> ', RULE], 'queued': story + ['', '⠋ Working… (esc to cancel)', RULE, '> ', RULE]},
        'ollama': {'model': 'Ollama · qwen3:8b', 'own': False, 'end': harness_end, 'queued': harness_busy},
    }


QUEUE_PRE = "addSent('c1','first queued message');addSent('c1','second queued message');feedSkin()"


def shoot(width: int, lines: list[str], png: Path, height: int = 800, wait_ms: int = 8000,
          cmd: list[str] | None = None, settle_ms: int = 800, pre: str = '', model: str = '') -> dict:
    """The run page at `width` x `height` with the chat on a session that printed `lines` and now waits.
    `cmd` (T237): run that command in ttyd instead (a real agent CLI, e.g. `claude_cmd()`), and give it `settle_ms`
    after the frame's first draw to reach its screen before the probe measures. `pre` (B1323): JS the page runs once
    the frame is drawn, before the settle (e.g. messages queued while the session works)."""
    ttyd, chromium = shutil.which('ttyd'), chrome()
    if not ttyd or not chromium:
        return {'skip': 'needs ttyd and chromium'}
    tmp = Path(tempfile.mkdtemp(prefix='session-shot-'))
    script = tmp / 'session.sh'
    script.write_text(session_script(lines), encoding='utf-8')
    tport = free_port()
    proc = subprocess.Popen([ttyd, '-W', '-p', str(tport), '-i', '127.0.0.1', '-b', f'/t/{TOKEN}/{NAME}',
                             *session_frame.ttyd_options('dark'), *(cmd or ['sh', str(script)])],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    srv = None
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{tport}/t/{TOKEN}/{NAME}/', timeout=2).read()
                break
            except OSError:
                time.sleep(0.1)
        srv = Serve(tport, wait_ms, settle_ms, pre, model)
        url = f'http://127.0.0.1:{srv.port}/?t={TOKEN}'
        return _drive(chromium, url, width, height, png, tmp, wait_ms)
    finally:
        if srv:
            srv.close()
        proc.kill()
        proc.wait()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    import sys
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 390
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(f'/tmp/session-shot-{w}.png')
    print(json.dumps(shoot(w, claude_end(), out), indent=1))
