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


def serve(fixture: Path = FIXTURE, port: int = 0, bind: str = '127.0.0.1'):
    """Start the lab; returns (server, lab). Its page files are looked at every LOOK s in a daemon thread."""
    lab = Lab(fixture)
    plain = W.Handler.do_GET

    def do_get(self) -> None:
        path = urlsplit(self.path).path
        if path == '/lab':
            return self.send(200, frame_html(), 'text/html; charset=utf-8')
        if path == '/lab/print':
            return self.send(200, lab.print, 'text/plain; charset=utf-8')
        if path == '/goals':  # B1042: no run state here, so the fixture's goals (none) instead of web_goal's
            return self.send(200, json.dumps({'ok': True, 'code': 0, 'out': '', 'argv': [],
                                              'goals': lab.snap.get('goals', [])}))
        return plain(self)

    W.Handler.do_GET = do_get
    srv = W.serve(TOKEN, port, bind, snap=lab.snapshot)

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
    a = ap.parse_args(argv)
    if a.make_fixture:
        print(make_fixture(Path(a.make_fixture)))
        return 0
    srv, _ = serve(a.fixture, a.port, a.bind)
    print(f'lab: http://{a.bind}:{srv.server_address[1]}/lab', flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        srv.stop()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
