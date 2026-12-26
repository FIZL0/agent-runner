#!/usr/bin/env python3
"""F704a: the lab. Serves the real run page (agent_runner/page, unchanged) from this checkout, fed a saved example
run snapshot instead of a live run, so a page change can be looked at in a busy run at once. A dev tool: no cli.py
command, not in the package.

    python3 tools/lab.py [--port N] [--fixture tests/fixtures/lab/busy.json]   open the printed /lab URL
    python3 tools/lab.py --make-fixture [path]                                  write the example snapshot again

/lab shows the page in a frame with a phone / tablet / wide width switch, and reloads it within about a second when
a page file (agent_runner/page/*, web_page.html) changes. / is the page itself, as a run serves it."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent_runner import web as W  # noqa: E402
from agent_runner import web_urls  # noqa: E402
from agent_runner import session_frame  # noqa: E402

FIXTURE = ROOT / 'tests' / 'fixtures' / 'lab' / 'busy.json'
TOKEN = 'lab'
WIDTHS = {'phone': 390, 'tablet': 820, 'wide': 1280}
LOOK = 0.3  # s between looks at the page files


def page_print() -> str:
    """A print of the page files as they are on disk now."""
    h = hashlib.sha256()
    for p in sorted(W.PAGE_DIR.glob('*')) + [Path(W.__file__).with_name('web_page.html')]:
        if p.is_file():
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


class Lab:
    """The page text, read again when its files change, and the fixture's snapshot."""

    def __init__(self, fixture: Path):
        self.snap = json.loads(fixture.read_text(encoding='utf-8'))
        self.print = ''
        self.lock = threading.Lock()
        self.fresh()

    def fresh(self) -> bool:
        """Load the page again when its files changed; True when they did."""
        now = page_print()
        with self.lock:
            if now == self.print:
                return False
            W.PAGE_TEXT = W.PAGE.read_text(encoding='utf-8')
            W.PAGE_PRINT = hashlib.sha256(W.PAGE_TEXT.encode('utf-8')).hexdigest()[:12]
            web_urls.PAGE_TEXT, web_urls.PAGE_PRINT = W.PAGE_TEXT, W.PAGE_PRINT
            self.print = now
            return True

    def snapshot(self) -> dict:
        s = copy.deepcopy(self.snap)
        s.update(page=W.PAGE_PRINT, boot=W.BOOT, restart_needed='')
        return s


FRAME = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>lab</title><style>
body{margin:0;font:14px system-ui;background:#555;display:flex;flex-direction:column;height:100vh}
nav{padding:6px;display:flex;gap:6px;background:#222;color:#eee;align-items:center}
nav button{font:inherit;padding:4px 10px}nav button.on{font-weight:bold;outline:2px solid #6af}
main{flex:1;display:flex;justify-content:center;overflow:auto}
iframe{border:0;background:#fff;height:100%}
</style></head><body><nav>lab<span id="w"></span>__BUTTONS__<span id="said"></span></nav>
<main><iframe id="f" src="/?t=__TOKEN__"></iframe></main><script>
const W=__WIDTHS__,f=document.getElementById('f');
function width(k){f.style.width=W[k]+'px';localStorage.labWidth=k;
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.w===k));}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>width(b.dataset.w));
width(W[localStorage.labWidth]?localStorage.labWidth:'phone');
let seen='';
async function look(){try{const p=await (await fetch('/lab/print')).text();
 if(seen&&p!==seen){f.contentWindow.location.reload();document.getElementById('said').textContent=' reloaded '+new Date().toLocaleTimeString();}
 seen=p;}catch(e){}setTimeout(look,500);}
look();
</script></body></html>"""


def frame_html() -> str:
    buttons = ''.join(f'<button data-w="{k}">{k} {v}</button>' for k, v in WIDTHS.items())
    return (FRAME.replace('__BUTTONS__', buttons).replace('__TOKEN__', TOKEN)
            .replace('__WIDTHS__', json.dumps(WIDTHS)))


PASS = ('/sw.js', '/snapshot', '/events')  # GETs the run page's own handler answers: they read only the lab's snapshot
HOME = '/home/'  # B1103: the lab's stand-in for Runner Home; its projects at /home/p/KEY/
HB_LINE = 'const HB=homeBase(location.pathname,HOME_PAGE), HKEY=homeKey(location.pathname);'


def lab_place(path: str) -> tuple[bool, str, str]:
    """Where a lab address is: (on the lab's Home page, the project key, the path as the run page knows it)."""
    if not path.startswith(HOME):
        return False, 'demo', path
    rest = path[len(HOME) - 1:]
    m = re.match(r'/p/([^/]+)(/.*)$', rest)
    return (False, m[1], m[2]) if m else (True, '', rest)


def lab_page(full: str, home: bool, key: str) -> bytes:
    """B1103: the run page, its Runner Home base made the lab's own /home/ (wherever the lab itself is: its own port,
    or under a run page's /lab/x/), so All projects, Home and the project links never leave the lab."""
    page = W.page_html(home).decode('utf-8')
    cut = len(full) - 1  # the lab's root is the address without the part this request named
    lab_hb = (f"const HB=location.pathname.slice(0,location.pathname.length-{cut})+'{HOME[1:]}', "
              f'HKEY={json.dumps(key)};')
    if HB_LINE not in page:
        raise RuntimeError('lab: the page no longer has its HB line; tools/lab.py must follow it')
    return page.replace(HB_LINE, lab_hb, 1).encode('utf-8')


def lab_projects(snap: dict) -> dict:
    """B1103: the lab's All projects: the fixture's own project and two made-up ones, all pages in the lab."""
    def row(key: str, state: str, needs: int, running: list[str]) -> dict:
        return {'key': key, 'name': key, 'root': f'/lab/{key}', 'state': state, 'paused': False, 'stopping': False,
                'slots': 3 if state != 'off' else None, 'running': running, 'titles': {}, 'queue': [], 'landed': [],
                'landed_n': 0, 'left': None, 'needs': needs, 'asks': [], 'options': {}, 'stuck': '', 'release': '',
                'today': {'landed': [], 'failed': []}, 'no_settings': '', 'agent_problem': '', 'example': False, 'page': f'p/{key}/'}
    own = [s['task'] for s in snap.get('sessions', []) if s.get('state') == 'running']
    return {'ok': True, 'machine': 'lab', 'projects': [row('demo', 'running', len(snap.get('needs', [])), own),
                                                       row('greeter', 'idle', 2, []), row('notes', 'off', 0, [])]}


def lab_answer(path: str) -> dict:
    """B1103: what the lab answers any action the page sends: done, and nothing ran."""
    return {'ok': True, 'code': 0, 'argv': [], 'out': f'The lab ran nothing for {path}.'}


def chat_of(snap: dict, name: str) -> dict | None:
    """B1102: the fixture's chat or slot `name`, or None."""
    return next((s for s in snap.get('sessions', []) if s.get('name') == name), None)


def chat_talk(s: dict) -> tuple[list[dict], str]:
    """B1102: an example chat's lines as feed entries, and how it stands: 'waiting' (it asked the person something),
    'working' (a tool step runs: c1 and every slot) or 'idle'."""
    title = re.sub(r'\s*\(\d+\)$', '', s.get('title') or s['name'])
    how = 'working' if s['name'] in ('c1',) or s.get('state') == 'running' else \
        'waiting' if s.get('needs_reply') else 'idle'
    rows = [{'kind': 'you', 'text': f'{title}: can you look into it?'},
            {'kind': 'say', 'text': f'Sure. I will read the code around "{title.lower()}" first.'},
            {'kind': 'tool', 'text': 'Read agent_runner/web.py'},
            {'kind': 'out', 'text': '742 lines'},
            {'kind': 'say', 'text': 'Found it: the page asks for it on every refresh, so it shows twice. '
                                    'A small change in one place fixes it.'}]
    for n in range(int(s.get('lab_long') or 0)):  # B1130: a long chat, for a page test that scrolls one
        rows += [{'kind': 'tool', 'text': f'Read agent_runner/page/{n:03d}-part.js'}, {'kind': 'out', 'text': f'{100 + n} lines'},
                 {'kind': 'say', 'text': f'Step {n + 1}: this part reads fine, so on to the next one.'}]
    if how == 'waiting':
        rows.append({'kind': 'say', 'text': 'Shall I make the change and add a test for it? (yes / no)'})
    elif how == 'working':
        rows += [{'kind': 'you', 'text': 'Yes, go ahead.'},
                 {'kind': 'tool', 'text': 'Bash python3 tests/test_web.py'}]
    else:
        rows += [{'kind': 'you', 'text': 'Thanks, that is all.'}, {'kind': 'say', 'text': 'Done. Nothing else is open.'}]
    for n, r in enumerate(rows):
        r['id'] = f'lab-{s["name"]}-{n}'
    return rows, how


def lab_feed(snap: dict, name: str) -> dict:
    """B1102: /feed/NAME in the lab: the example chat's lines, never a real transcript."""
    s = chat_of(snap, name)
    if not s:
        return {'ok': False, 'name': name, 'entries': [], 'more': False, 'link': '', 'out': f'The lab has no {name}.'}
    return {'ok': True, 'name': name, 'entries': chat_talk(s)[0], 'more': False, 'link': ''}


def chat_screen(fixture: Path, name: str) -> int:
    """B1102: what an example chat's terminal runs (`lab.py --chat NAME`): its lines as the agent CLI draws them, then
    a prompt that sends nothing anywhere."""
    s = chat_of(json.loads(fixture.read_text(encoding='utf-8')), name) or {'name': name, 'title': name}
    rows, how = chat_talk(s)
    dim, bold, off, mark = '\x1b[2m', '\x1b[1m', '\x1b[0m', '\x1b[38;5;173m'
    for r in rows:
        if r['kind'] == 'you':
            print(f'\n{dim}>{off} {r["text"]}\n')
        elif r['kind'] == 'say':
            print(f'{mark}⏺{off} {r["text"]}\n')
        elif r['kind'] == 'tool':
            print(f'{mark}⏺{off} {bold}{r["text"]}{off}')
        else:
            print(f'  ⎿  {dim}{r["text"]}{off}\n')
    if how == 'working':
        print(f'{mark}✻ Working… (42s · esc to interrupt){off}\n')
    if s.get('lab_box'):  # B1246: the agent CLI's own prompt box and mode line under it, as a real session draws them
        rule = '─' * shutil.get_terminal_size((60, 20)).columns
        print(f'{dim}{rule}{off}\n❯ \n{dim}{rule}{off}\n  ⏵⏵ bypass permissions on (shift+tab to cycle)', end='', flush=True)
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            return 0
    while True:
        try:
            said = input('> ')
        except (EOFError, KeyboardInterrupt):
            return 0
        if said.strip():
            print(f'\n{mark}⏺{off} {dim}(The lab sends nothing: this chat is an example.){off}\n')


class LabTerminals:
    """B1102: one ttyd per example chat, running `chat_screen`: a live-looking session, nothing real behind it."""

    def __init__(self, fixture: Path):
        self.fixture, self.procs, self.lock = fixture, {}, threading.Lock()

    def port(self, name: str) -> int | None:
        import socket
        import subprocess as sp
        from agent_runner import ui_model_chat
        with self.lock:
            p = self.procs.get(name)
            if p and p[0].poll() is None:
                return p[1]
            ttyd = ui_model_chat.find_ttyd()
            if not ttyd:
                return None
            with socket.create_server(('127.0.0.1', 0)) as so:
                port = so.getsockname()[1]
            argv = [ttyd, '-W', '-p', str(port), '-i', '127.0.0.1', '-b', f'/t/{TOKEN}/{name}',
                    *session_frame.ttyd_options('dark'), sys.executable, str(Path(__file__).resolve()),
                    '--chat', name, '--fixture', str(self.fixture)]
            proc = sp.Popen(argv, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True)
            end = time.monotonic() + 5
            while time.monotonic() < end and proc.poll() is None:
                try:
                    socket.create_connection(('127.0.0.1', port), timeout=0.5).close()
                    break
                except OSError:
                    time.sleep(0.05)
            self.procs[name] = (proc, port)
            return port

    def close(self) -> None:
        with self.lock:
            for proc, _ in self.procs.values():
                if proc.poll() is None:
                    proc.terminate()
            self.procs.clear()


def serve(fixture: Path = FIXTURE, port: int = 0, bind: str = '127.0.0.1'):
    """Start the lab; returns (server, lab). Its page files are looked at every LOOK s in a daemon thread."""
    lab = Lab(fixture)
    terms = LabTerminals(fixture)
    if not hasattr(W.Handler, 'lab_plain'):  # the run page's own handlers, once, whatever lab was started before
        W.Handler.lab_plain = (W.Handler.do_GET, W.Handler.do_POST)
    plain = W.Handler.lab_plain[0]

    def do_get(self) -> None:
        full = urlsplit(self.path).path
        if full == '/lab':
            return self.send(200, frame_html(), 'text/html; charset=utf-8')
        if full == '/lab/print':
            return self.send(200, lab.print, 'text/plain; charset=utf-8')
        home, key, path = lab_place(full)
        if path.startswith('/t/'):  # B1102: an example chat's terminal, the lab's own ttyd
            bits = path.split('/', 4)
            if len(bits) < 5 or bits[2] != TOKEN or not chat_of(lab.snap, bits[3]):
                return self.send(404, json.dumps({'ok': False, 'out': 'The lab has no such session.'}))
            got = terms.port(bits[3])
            if not got:
                return self.send(502, '<pre>ttyd is not installed</pre>', 'text/html; charset=utf-8')
            q = urlsplit(self.path).query
            return session_frame.frame(self, got, path + (f'?{q}' if q else ''), bits[3], 'dark')
        if not self.allowed():
            return self.refuse()
        if path.startswith('/feed/'):  # B1102: the example chat's lines
            return self.send(200, json.dumps(lab_feed(lab.snap, path.split('/')[2]), ensure_ascii=False))
        if path.startswith('/live/'):  # F758: an example chat's /live, from the fixture's 'lab_live' (a closed question)
            got = (lab.snap.get('lab_live') or {}).get(path.split('/')[2])
            if got:
                return self.send(200, json.dumps({'ok': True, 'status': 'idle', 'since': 0, 'mode': '', 'queued': 0,
                                                  'ask': None, 'asks': [], 'tasks': [], **got}, ensure_ascii=False))
        if path.startswith('/terminal/'):  # B1102: where its live-looking terminal is
            name = path.split('/')[2]
            if chat_of(lab.snap, name) and terms.port(name):
                return self.send(200, json.dumps({'ok': True, 'port': srv.server_address[1],
                                                  'path': f'/t/{TOKEN}/{name}/', 'look': 'dark'}))
            return self.send(200, json.dumps({'ok': False, 'mode': 'none', 'live': True,
                                              'out': 'The lab cannot show this terminal (is ttyd installed?).'}))
        if path in ('/', '/index.html'):  # B1103: the page, its All projects and Home links kept in the lab
            return session_frame.send_page(self, lab_page(full, home, key), 'text/html; charset=utf-8', {})
        if home and path == '/projects':  # B1103: the lab's own Runner Home, never the real one
            return self.send(200, json.dumps(lab_projects(lab.snap), ensure_ascii=False))
        if path == '/goals':  # B1042: no run state here, so the fixture's goals (none) instead of web_goal's
            return self.send(200, json.dumps({'ok': True, 'code': 0, 'out': '', 'argv': [],
                                              'goals': lab.snap.get('goals', [])}))
        if path in PASS or W.home_screen.icon_at(path) or path == '/' + W.home_screen.MANIFEST:
            self.path = path + ('?' + urlsplit(self.path).query if urlsplit(self.path).query else '')
            return plain(self)
        return self.send(200, json.dumps({'ok': False, 'code': 1, 'argv': [], 'out': f'The lab has no {path}.'}))

    def do_post(self) -> None:  # B1103: every action gets the lab's answer; nothing real runs or changes
        size = int(self.headers.get('Content-Length') or 0)
        if size:
            self.rfile.read(size)
        if not self.allowed():
            return self.refuse()
        self.send(200, json.dumps(lab_answer(lab_place(urlsplit(self.path).path)[2])))

    W.Handler.do_GET = do_get
    W.Handler.do_POST = do_post
    srv = W.serve(TOKEN, port, bind, snap=lab.snapshot)
    stop = srv.stop

    def stop_all() -> None:  # B1102: the example chats' ttyds end with the lab
        terms.close()
        stop()
    srv.stop = stop_all
    def watch() -> None:
        while not srv.stopped.wait(LOOK):
            if lab.fresh():
                srv.snaps.fresh()

    threading.Thread(target=watch, name='lab-watch', daemon=True).start()
    return srv, lab


def make_fixture(out: Path = FIXTURE) -> Path:
    """Write the example snapshot: the demo project's own, made busy (3 running slots, 17 Needs you, 38 chats, a
    waiting concept)."""
    from agent_runner import demo
    from agent_runner import state as S
    root = demo.make(Path(tempfile.mkdtemp(prefix='lab-')) / 'demo')
    S.init(root)
    s = json.loads(json.dumps(W.run_snapshot(), default=str))
    now = int(time.time())
    q = s['queue'] or [{'id': 'F1', 'title': 'a task', 'files': []}]
    s.update(up=True, slots=3, status=['run up: running'], machine='lab', at='2025-01-01 12:00:00', home={})
    s['run'] = {**s.get('run', {}), 'state': 'Running'} if isinstance(s.get('run'), dict) else s.get('run')
    slots = [{'name': f's{n}', 'task': t['id'], 'title': t['title'], 'minutes': 4 + 9 * n, 'state': 'running',
              'gate': '', 'files': t.get('files', []), 'link': '', 'terminal': f'./terminal/s{n}'}
             for n, t in enumerate(q[:3], 1)]
    topics = ['Why is the gate slow', 'Release notes for 0.9', 'Phone layout of Needs you', 'Rename greet',
              'Fix the flaky merge test', 'Plan the Welsh greeting', 'Usage this week', 'Dark theme colours']
    chats = []
    for n in range(1, 39):
        quiet = n > 12
        chats.append({'name': f'c{n}', 'task': '', 'title': f'{topics[n % len(topics)]} ({n})', 'minutes': None,
                      'state': 'closed' if quiet else 'live', 'files': [], 'terminal': '', 'link': '',
                      'last': 'claude' if n % 3 else 'person', 'at': now - 300 * n, 'needs_reply': n in (2, 5, 9),
                      'renamed': False, **({'closed': True} if quiet else {})})
    s['sessions'] = chats + slots
    base = s['needs'][0] if s['needs'] else None
    needs = []
    if base:
        for n in range(17):
            r = copy.deepcopy(base)
            label = ('DECIDE', 'CONFIRM', 'BLOCKED')[n % 3]
            r.update(id=f'F{100 + n}', label=label, title=f'{base["title"]} ({n + 1})', age=f'{n + 1}h')
            r['detail'] = {**r['detail'], 'said': {'DECIDE': 'Choose', 'CONFIRM': 'Check',
                                                   'BLOCKED': 'Do'}[label]}
            if label != 'DECIDE':
                r.update(options=[], answers=[], acts=['need_later', 'need_chat', 'need_drop'], labels={})
            needs.append(r)
    s['needs'] = needs
    recs = [{'id': r['id'], 'value': r['options'][0]['name'], 'ask': r['ask']} for r in needs if r.get('options')]
    s['needs_digest'] = {'count': len(needs), 'old': 0, 'recs': recs,
                         'line': f'Needs you: {len(needs)} items. {len(recs)} have a recommended answer.'}
    s['concepts'] = [{'id': 'K9', 'concept': 'K9', 'title': 'a greeting card page: three ways to lay it out',
                      'url': '', 'copy': '', 'lead': 'Concept K9 waits for your pick.'}]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--port', type=int, default=8790)
    ap.add_argument('--bind', default='127.0.0.1')
    ap.add_argument('--fixture', type=Path, default=FIXTURE)
    ap.add_argument('--make-fixture', nargs='?', const=str(FIXTURE), metavar='PATH')
    ap.add_argument('--chat', metavar='NAME', help='B1102: draw example chat NAME (what its terminal in the lab runs)')
    a = ap.parse_args(argv)
    if a.chat:
        return chat_screen(a.fixture, a.chat)
    if a.make_fixture:
        print(make_fixture(Path(a.make_fixture)))
        return 0
    srv, _ = serve(a.fixture, a.port, a.bind)
    print(f'lab: http://{a.bind}:{srv.server_address[1]}/lab', flush=True)
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # B1102: its chats' ttyds end with it
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        srv.stop()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
