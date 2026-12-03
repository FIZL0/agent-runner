"""F631 (concept K38, option D): an Add-task button any site can show.

The person connects their runner to a site once (GET /embed/connect?origin=O&repo=R, opened with the run page's
key, where they approve the site). From then on that site's page may POST /embed/task {"repo", "text", "kind"}
from the person's own browser to the person's own runner; the runner queues the task and answers its id and a key
for that task only. The site frames /embed/task/<id>?k=KEY, which shows the task's progress, then the review:
Accept, Ask for changes or Drop. CORS answers and the frame's `frame-ancestors` name only approved sites.

Kept in <notes>/embed.json: {"sites": {origin: {"at": ts, "repo": url}}, "tasks": {id: {"key": sha256,
"origin": o, "at": ts, "verdict": ...}}}. Runner Home (home.py) finds the project by its git URL and forwards.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import re
import secrets
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

FILE = 'embed.json'
KINDS = set('BFTDRC')
VERDICTS = ('accept', 'changes', 'drop')
_lock = threading.Lock()
ORIGIN = re.compile(r'https?://[A-Za-z0-9.\-]+(:\d+)?')


# --- the store ---------------------------------------------------------------------------------------------

def load(path: Path) -> dict:
    try:
        d = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    return {'sites': dict(d.get('sites') or {}), 'tasks': dict(d.get('tasks') or {})}


def save(path: Path, d: dict) -> None:
    Path(path).write_text(json.dumps(d, indent=1), encoding='utf-8')


def approve(path: Path, origin: str, repo: str = '') -> bool:
    """Add `origin` to the approved sites; False when it is no web origin."""
    if not ORIGIN.fullmatch(origin or ''):
        return False
    with _lock:
        d = load(path)
        d['sites'][origin] = {'at': int(time.time()), 'repo': repo}
        save(path, d)
    return True


def remove(path: Path, origin: str) -> None:
    with _lock:
        d = load(path)
        d['sites'].pop(origin, None)
        save(path, d)


def approved(path: Path, origin: str) -> bool:
    return bool(origin) and origin in load(path)['sites']


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def give_key(path: Path, tid: str, origin: str) -> str:
    """A new key that opens task `tid` only; the store keeps its hash."""
    key = secrets.token_urlsafe(24)
    with _lock:
        d = load(path)
        d['tasks'][tid] = {'key': _hash(key), 'origin': origin, 'at': int(time.time())}
        save(path, d)
    return key


def task_of(path: Path, tid: str, key: str) -> dict | None:
    """The stored record of `tid` when `key` is its key, else None."""
    rec = load(path)['tasks'].get(tid)
    if not rec or not key or not hmac.compare_digest(rec['key'], _hash(key)):
        return None
    return rec


def set_verdict(path: Path, tid: str, verdict: str, note: str = '') -> None:
    with _lock:
        d = load(path)
        if tid in d['tasks']:
            d['tasks'][tid].update(verdict=verdict, note=note, verdict_at=int(time.time()))
            save(path, d)


# --- the repo, by its git URL ------------------------------------------------------------------------------

def norm_repo(url: str) -> str:
    """`git@github.com:a/b.git`, `https://github.com/a/b` and `ssh://git@github.com/a/b.git` all give
    `github.com/a/b`."""
    u = (url or '').strip().rstrip('/')
    u = re.sub(r'^[a-z+]+://', '', u)
    u = re.sub(r'^[^@/]+@', '', u)
    u = re.sub(r'^([^/:]+):(?!\d)', r'\1/', u)
    u = re.sub(r'\.git$', '', u)
    return u.lower()


def repo_urls(root: Path) -> list[str]:
    """The git remote URLs of the repo at `root`."""
    try:
        r = subprocess.run(['git', '-C', str(root), 'remote', '-v'], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    return sorted({ln.split()[1] for ln in r.stdout.splitlines() if len(ln.split()) > 1})


def same_repo(root: Path, url: str) -> bool:
    want = norm_repo(url)
    return bool(want) and any(norm_repo(u) == want for u in repo_urls(root))


# --- the task's state --------------------------------------------------------------------------------------

def task_state(todo_lines: list[str], done_lines: list[str], tid: str) -> dict:
    """{'state': queued|running|finished|dropped|gone, 'title'} of `tid` in the plan's lines."""
    from agent_runner import plan as P
    for lines, where in ((todo_lines, 'todo'), (done_lines, 'done')):
        for _, box, t, rest, _ in P.iter_tasks(lines):
            if t.rstrip('.') != tid:
                continue
            title = re.sub(r'\s+\|\s+files:.*$', '', rest).strip(' -*')
            if box == '~':
                state = 'running'
            elif box == ' ':
                state = 'queued' if where == 'todo' else 'dropped'
            elif box == 'x':
                state = 'finished'
            else:
                state = 'dropped'
            return {'state': state, 'title': title[:300]}
    return {'state': 'gone', 'title': ''}


# --- the HTTP side (called by web.Handler) -----------------------------------------------------------------

def cors(h, origin: str) -> None:
    h.send_header('Access-Control-Allow-Origin', origin)
    h.send_header('Vary', 'Origin')
    h.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
    h.send_header('Access-Control-Allow-Headers', 'Content-Type')
    h.send_header('Access-Control-Max-Age', '600')


def _send(h, code: int, body, origin: str = '', ctype: str = 'application/json; charset=utf-8',
          frame: str = '') -> None:
    data = (json.dumps(body, ensure_ascii=False) if isinstance(body, dict) else body).encode('utf-8')
    h.send_response(code)
    h.send_header('Content-Type', ctype)
    h.send_header('Content-Length', str(len(data)))
    h.send_header('Cache-Control', 'no-store')
    h.send_header('Referrer-Policy', 'no-referrer')
    if origin:
        cors(h, origin)
    h.send_header('Content-Security-Policy', f"frame-ancestors {frame or chr(39) + 'self' + chr(39)}")
    h.end_headers()
    h.wfile.write(data)


def _body(h) -> dict:
    try:
        d = json.loads(h.rfile.read(int(h.headers.get('Content-Length') or 0)) or b'{}')
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


class Run:
    """What the handler needs of the run: the store, the repo, the plan, and the actions. A test swaps it."""

    def __init__(self):
        from agent_runner import state as S
        self.S = S

    def store(self) -> Path:
        return self.S.C.notes(FILE)

    def root(self) -> Path:
        return self.S.C.root

    def name(self) -> str:
        return self.S.C.root.name

    def lines(self) -> tuple[list[str], list[str]]:
        from agent_runner import plan as P
        return P.lines(self.S.C.todo), P.lines(self.S.C.done)

    def add(self, kind: str, text: str) -> dict:
        from agent_runner.ui_model_actions import plan_add
        return plan_add(kind, text)

    def drop(self, tid: str, why: str) -> dict:
        from agent_runner.ui_model_actions import drop
        return drop(tid, why)


RUN: list = [None]  # a test puts its own Run here


def run() -> Run:
    if RUN[0] is None:
        RUN[0] = Run()
    return RUN[0]


def route(h, method: str, path: str) -> bool:
    """Answer an /embed/ request on the run's page server; False when `path` is no embed path. `h.allowed()`
    (the run page's key) is asked only where the person themself acts (connect, approve)."""
    if not path.startswith('/embed/'):
        return False
    r, origin = run(), h.headers.get('Origin') or ''
    store = r.store()
    ok_origin = origin if approved(store, origin) else ''
    q = parse_qs(urlsplit(h.path).query)
    if method == 'OPTIONS':
        if ok_origin:
            h.send_response(204)
            cors(h, ok_origin)
            h.send_header('Content-Length', '0')
            h.end_headers()
        else:
            _send(h, 403, {'ok': False, 'out': 'this site is not approved'})
        return True
    if path == '/embed/connect' and method == 'GET':
        if not h.allowed():
            _send(h, 403, {'ok': False, 'out': 'open this with the run page\'s key'})
            return True
        site = (q.get('origin') or [''])[0]
        _send(h, 200, connect_page(site, r.name(), approved(store, site)), ctype='text/html; charset=utf-8')
        return True
    if path == '/embed/approve' and method == 'POST':
        # with the key, and from the runner's own page: a JSON body a cross-site form cannot send
        same = h.headers.get('Sec-Fetch-Site', 'same-origin') in ('same-origin', 'none')
        if not h.allowed() or not same or 'application/json' not in (h.headers.get('Content-Type') or ''):
            h.rfile.read(int(h.headers.get('Content-Length') or 0))
            _send(h, 403, {'ok': False, 'out': 'approve sites from the runner\'s own page'})
            return True
        b = _body(h)
        site = str(b.get('origin') or '')
        if b.get('remove'):
            remove(store, site)
            _send(h, 200, {'ok': True})
        elif approve(store, site, str(b.get('repo') or '')):
            _send(h, 200, {'ok': True})
        else:
            _send(h, 400, {'ok': False, 'out': 'not a web origin'})
        return True
    if path == '/embed/task' and method == 'POST':
        b = _body(h)
        if not ok_origin:
            _send(h, 403, {'ok': False, 'out': 'connect this site to your runner first'}, origin)
            return True
        repo = str(b.get('repo') or (q.get('repo') or [''])[0])
        if not same_repo(r.root(), repo):
            _send(h, 404, {'ok': False, 'out': 'this runner has no such repo'}, ok_origin)
            return True
        given = load(store)['sites'][ok_origin].get('repo') or ''
        if given and norm_repo(given) != norm_repo(repo):  # the site was approved for another repo
            _send(h, 403, {'ok': False, 'out': 'this site was approved for another repo'}, ok_origin)
            return True
        text = ' '.join(str(b.get('text') or '').split())[:2000]
        kind = str(b.get('kind') or 'F').upper()
        if not text or kind not in KINDS:
            _send(h, 400, {'ok': False, 'out': 'give the task\'s words, and a kind of B F T D R C'}, ok_origin)
            return True
        res = r.add(kind, text)
        m = re.search(r'^added (\w+)', res.get('out') or '', re.M)
        if not res.get('ok') or not m:
            _send(h, 409, {'ok': False, 'out': res.get('out') or 'not added'}, ok_origin)
            return True
        tid = m[1]
        key = give_key(store, tid, ok_origin)
        base = (q.get('base') or ['/'])[0]  # Runner Home's /p/KEY/ for the project
        base = base if re.fullmatch(r'/(p/[\w.\-]+/)?', base) else '/'
        _send(h, 200, {'ok': True, 'id': tid, 'key': key, 'url': f'{base}embed/task/{tid}?k={key}'}, ok_origin)
        return True
    m = re.fullmatch(r'/embed/task/([A-Za-z]\w*)(/state|/review)?', path)
    if not m:
        _send(h, 404, {'ok': False, 'out': 'no such embed path'})
        return True
    tid, part = m[1], m[2] or ''
    key = (q.get('k') or [''])[0]
    rec = task_of(store, tid, key)
    frame = rec['origin'] if rec and approved(store, rec['origin']) else ''
    if rec is None or not frame:
        if method == 'POST':
            h.rfile.read(int(h.headers.get('Content-Length') or 0))
        _send(h, 403, {'ok': False, 'out': 'no such task, or its key is wrong'})
        return True
    if part == '' and method == 'GET':
        _send(h, 200, task_page(tid, frame), ctype='text/html; charset=utf-8', frame=frame)
        return True
    if part == '/state' and method == 'GET':
        st = task_state(*r.lines(), tid)
        _send(h, 200, {'ok': True, 'id': tid, **st, 'verdict': rec.get('verdict', ''), 'note': rec.get('note', '')})
        return True
    if part == '/review' and method == 'POST':
        b = _body(h)
        v, note = str(b.get('verdict') or ''), ' '.join(str(b.get('note') or '').split())[:2000]
        if v not in VERDICTS or (v == 'changes' and not note):
            _send(h, 400, {'ok': False, 'out': 'say accept, drop, or changes with what to change'})
            return True
        out = {'ok': True}
        if v == 'changes':
            res = r.add(tid[0].upper() if tid[0].upper() in KINDS else 'F', f'Changes to {tid}: {note}')
            n = re.search(r'^added (\w+)', res.get('out') or '', re.M)
            out = {'ok': bool(res.get('ok')), 'out': res.get('out', ''), 'follow_up': n[1] if n else ''}
        elif v == 'drop' and task_state(*r.lines(), tid)['state'] in ('queued', 'running'):
            res = r.drop(tid, f'dropped from {rec["origin"]}')
            out = {'ok': bool(res.get('ok')), 'out': res.get('out', '')}
        if out['ok']:
            set_verdict(store, tid, v, note)
        _send(h, 200 if out['ok'] else 409, out)
        return True
    _send(h, 405, {'ok': False, 'out': 'not on this path'})
    return True


# --- the pages ---------------------------------------------------------------------------------------------

CSS = """
:root{--bg:#fff;--fg:#1c1c1e;--muted:#6b6b70;--line:#d8d8dc;--accent:#2f6fde;--onaccent:#fff;--ok:#2e9a50;
--warn:#c98a10;--bad:#c8372d}
@media (prefers-color-scheme:dark){:root{--bg:#1c1c1e;--fg:#f2f2f4;--muted:#a0a0a6;--line:#3a3a3e;--accent:#5b8ff0;
--ok:#4cc072;--warn:#e0a630;--bad:#e5584c}}
body{margin:0;padding:14px;background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,sans-serif}
h1{font-size:1.05rem;margin:0 0 6px}p{margin:6px 0}.muted{color:var(--muted)}
button{font:inherit;padding:7px 14px;border-radius:.5rem;border:1px solid var(--line);background:none;color:var(--fg);
cursor:pointer;margin:4px 6px 0 0}button.main{background:var(--accent);border-color:var(--accent);color:var(--onaccent)}
button.bad{color:var(--bad)}textarea{width:100%;box-sizing:border-box;font:inherit;padding:6px;border-radius:.5rem;
border:1px solid var(--line);background:none;color:var(--fg);min-height:4em}
.state{display:inline-block;padding:2px 9px;border-radius:1rem;border:1px solid currentColor;font-size:.85rem}
.queued{color:var(--muted)}.running{color:var(--warn)}.finished{color:var(--ok)}.dropped,.gone{color:var(--bad)}
"""


def connect_page(site: str, project: str, already: bool) -> str:
    s, p = html.escape(site), html.escape(project)
    if not ORIGIN.fullmatch(site or ''):
        body = '<h1>Connect a site</h1><p>This link names no site.</p>'
    else:
        body = f"""<h1>Let {s} add tasks to {p}?</h1>
<p class="muted">That site can then queue tasks in {p} from this browser, and show each task it added, with its
review. It sees nothing else of your runner.</p>
<p id="said">{'Already approved.' if already else ''}</p>
<button class="main" id="yes">Approve {s}</button><button id="no">Cancel</button>"""
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Connect a site</title><style>{CSS}</style></head><body>{body}<script>
const site={json.dumps(site)};
function tell(ok){{if(window.opener)window.opener.postMessage({{runner:ok?'connected':'cancelled'}},site);}}
const y=document.getElementById('yes'),n=document.getElementById('no');
if(y)y.onclick=async()=>{{const r=await fetch('approve'+location.search,{{method:'POST',
headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{origin:site,
repo:new URLSearchParams(location.search).get('repo')||''}})}});
document.getElementById('said').textContent=r.ok?'Approved. You can close this window.':'Not approved: '+(await r.text());
if(r.ok){{tell(true);setTimeout(()=>window.close(),600);}}}};
if(n)n.onclick=()=>{{tell(false);window.close();}};
</script></body></html>"""


def task_page(tid: str, site: str) -> str:
    t = html.escape(tid)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{t}</title><style>{CSS}</style></head><body>
<h1>{t} <span id="st" class="state queued">Queued</span></h1><p id="title" class="muted"></p>
<div id="review" hidden><p>Review the finished work:</p>
<button class="main" data-v="accept">Accept</button><button data-v="changes">Ask for changes</button>
<button class="bad" data-v="drop">Drop</button>
<div id="ch" hidden><textarea id="note" placeholder="What to change"></textarea>
<button class="main" id="send">Send</button></div></div>
<p id="said"></p>
<script>
const WORDS={{queued:'Queued',running:'Running',finished:'Finished',dropped:'Dropped',gone:'Not in the plan'}};
const k=location.search;let timer;
function tell(m){{parent.postMessage({{runner:'task',...m}},{json.dumps(site)});}}
async function poll(){{try{{const r=await fetch('{t}/state'+k);const d=await r.json();
const st=document.getElementById('st');st.textContent=WORDS[d.state]||d.state;st.className='state '+d.state;
document.getElementById('title').textContent=d.title;
const done=d.state==='finished'||d.state==='dropped';
document.getElementById('review').hidden=!(d.state==='finished'&&!d.verdict);
if(d.verdict)document.getElementById('said').textContent={{accept:'Accepted.',drop:'Dropped.',
changes:'Changes asked: '+d.note}}[d.verdict];
tell({{id:d.id,state:d.state,verdict:d.verdict}});if(done&&d.verdict)return;}}catch(e){{}}
timer=setTimeout(poll,4000);}}
async function review(v,note){{const r=await fetch('{t}/review'+k,{{method:'POST',
headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{verdict:v,note:note||''}})}});
const d=await r.json();document.getElementById('said').textContent=d.ok?'':(d.out||'Not sent');
clearTimeout(timer);poll();}}
document.querySelectorAll('#review [data-v]').forEach(b=>b.onclick=()=>{{
if(b.dataset.v==='changes'){{document.getElementById('ch').hidden=false;return;}}review(b.dataset.v);}});
document.getElementById('send').onclick=()=>{{const n=document.getElementById('note').value.trim();
if(n)review('changes',n);}};
poll();
</script></body></html>"""
