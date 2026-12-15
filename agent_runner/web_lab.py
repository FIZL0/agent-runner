"""F709: the lab chat through the run page, at <run page>/lab.

F764: the lab is agent-lab (~/repos/agent-lab, or [lab] path), started with its agent-runner adapter as
`python3 -m lab --adapter adapters/agent_runner --chat --port 0`, the run's checkout passed as AGENT_RUNNER_CHECKOUT.
The lab only listens on 127.0.0.1, so a phone never reaches it. The run page starts it on demand (agent-runner's own
checkout only, when agent-lab is there) and passes requests on to it, behind the run page's own token:

    /lab            the lab chat's page; opened with the token, it sets a cookie that lets in the lab's own requests
    /lab/here       {"lab": true|false}: whether this project has the lab (the Devices page shows its link then)
    /lab/x/<rest>   passed on to the lab as /<rest>, streamed back (its live page reload and its /events)

The lab's page uses addresses from its root ('/lab/print', '/?t='); they are turned into ones under /lab/x/, which
are relative, so they work under Runner Home's /p/<project>/ too.
"""
from __future__ import annotations

import atexit
import hmac
import http.client
import os
import subprocess as sp
import sys
import threading
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from agent_runner import state as S

LAB_TOKEN = 'lab'  # agent-lab's lab/server.py TOKEN
LAB_COOKIE = 'lab_t'  # agent-lab's lab/server.py COOKIE: its token
LAB_OWN = {'lab_frame'}  # agent-lab's other cookies, passed on (lab/sleep.py FRAME_COOKIE)
COOKIE = 'ar_lab'
LAB_PATH = '~/repos/agent-lab'  # where agent-lab is, unless [lab] path says
ADAPTER = Path('adapters') / 'agent_runner'
HOP = {'connection', 'keep-alive', 'transfer-encoding', 'te', 'trailer', 'upgrade', 'proxy-authorization',
       'proxy-authenticate', 'host', 'cookie', 'x-token', 'authorization'}
_lock = threading.Lock()
_lab: dict = {}  # root -> (Popen, port)


def root() -> Path | None:
    r = getattr(S.C, 'root', None) if S.C else None
    return Path(r) if r else None


def lab_dir() -> Path:
    """agent-lab's folder: [lab] path in the run's settings, else ~/repos/agent-lab."""
    raw = getattr(S.C, 'raw', None) if S.C else None
    got = (raw.get('lab') or {}).get('path') if isinstance(raw, dict) else None
    return Path(str(got or LAB_PATH)).expanduser()


def here(r: Path | None = None) -> bool:
    """The lab is there for agent-runner's own checkout only, and only when agent-lab and its adapter are found."""
    r = r or root()
    lab = lab_dir()
    return (bool(r) and (r / 'agent_runner' / 'web.py').is_file() and (lab / 'lab' / '__main__.py').is_file()
            and (lab / ADAPTER / 'adapter.py').is_file())


def start(r: Path) -> int:
    """The lab's port, started now when it is not running; 0 when it does not start."""
    with _lock:
        p, port = _lab.get(r, (None, 0))
        if p is not None and p.poll() is None:
            return port
        lab = lab_dir()
        p = sp.Popen([sys.executable, '-m', 'lab', '--adapter', str(lab / ADAPTER), '--chat', '--port', '0'],
                     cwd=lab, env={**os.environ, 'AGENT_RUNNER_CHECKOUT': str(r)}, stdout=sp.PIPE,
                     stderr=sp.DEVNULL, stdin=sp.DEVNULL, text=True)
        got: list[str] = []
        t = threading.Thread(target=lambda: got.append(p.stdout.readline()), daemon=True)
        t.start()
        t.join(20)
        line = got[0] if got else ''
        try:
            port = int(line.strip().rsplit(':', 1)[1].split('/')[0])
        except (IndexError, ValueError):
            p.kill()
            return 0
        if not _lab:
            atexit.register(stop_all)  # the lab ends with the run page
        _lab[r] = (p, port)
        return port


def stop_all() -> None:
    with _lock:
        for p, _ in _lab.values():
            if p.poll() is None:
                p.kill()
        _lab.clear()


def rewrite(page: str) -> str:
    """The lab's root addresses, made relative to /lab (the page's own address)."""
    return (page.replace("'/lab/", "'lab/x/lab/").replace('"/?t=', '"lab/x/?t='))


def cookie_ok(h) -> bool:
    c = SimpleCookie()
    try:
        c.load(h.headers.get('Cookie') or '')
    except Exception:  # noqa: BLE001 - a bad cookie header lets nothing in
        return False
    got = c[COOKIE].value if COOKIE in c else ''
    return bool(got) and hmac.compare_digest(got.encode(), lab_key(h.server.token).encode())


def lab_key(token: str) -> str:
    """The cookie's value: made from the token, so it lets in the lab only and never gives the token away."""
    return hmac.new(token.encode(), b'F709 lab', 'sha256').hexdigest()


def route(h, method: str, path: str) -> bool:
    """Answer a /lab request on handler `h`; False when the path is not the lab's."""
    if path != '/lab' and not path.startswith('/lab/'):
        return False
    if path == '/lab/here':
        if not h.allowed():
            if method == 'POST':
                h.unread()
            h.refuse()
        else:
            h.send(200, '{"lab": %s}' % ('true' if here() else 'false'))
        return True
    if path != '/lab' and not path.startswith('/lab/x/'):
        return False
    keyed = h.allowed()
    if not keyed and not cookie_ok(h):
        if method == 'POST':
            h.unread()
        h.refuse()
        return True
    r = root()
    if not here(r):
        h.send(404, '{"ok": false, "out": "this project has no lab"}')
        return True
    port = start(r)
    if not port:
        h.send(502, '{"ok": false, "out": "the lab did not start"}')
        return True
    if path == '/lab':
        return _page(h, port)
    _forward(h, method, port, target(path, urlsplit(h.path).query))
    return True


def target(path: str, query: str) -> str:
    """B1095: the lab's address for /lab/x/<rest>. Its t is always the lab's own token: Runner Home puts the run's
    token in place of the page's t=lab, and the lab refuses that one."""
    q = [(k, v) for k, vs in parse_qs(query, keep_blank_values=True).items() if k != 't' for v in vs]
    if 't' in parse_qs(query, keep_blank_values=True):
        q.insert(0, ('t', LAB_TOKEN))
    return '/' + path[len('/lab/x/'):] + (('?' + urlencode(q)) if q else '')


def lab_cookies(given: str) -> str:
    """F764: the cookies the lab gets: its own token cookie (this relay has already let the request in), and the
    lab's own cookies the page holds (its sleep fake), never the run page's."""
    keep = [p.strip() for p in given.split(';') if p.strip().split('=', 1)[0] in LAB_OWN]
    return '; '.join([f'{LAB_COOKIE}={LAB_TOKEN}', *keep])


def _page(h, port: int) -> bool:
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
    try:
        conn.request('GET', f'/lab/chat?t={LAB_TOKEN}')
        body = conn.getresponse().read().decode('utf-8')
    except OSError as e:
        h.send(502, '{"ok": false, "out": "the lab did not answer: %s"}' % type(e).__name__)
        return True
    finally:
        conn.close()
    data = rewrite(body).encode('utf-8')
    h.send_response(200)
    h.send_header('Content-Type', 'text/html; charset=utf-8')
    h.send_header('Content-Length', str(len(data)))
    h.send_header('Cache-Control', 'no-store')
    h.send_header('Set-Cookie', f'{COOKIE}={lab_key(h.server.token)}; HttpOnly; SameSite=Strict')
    h.end_headers()
    h.wfile.write(data)
    return True


def _forward(h, method: str, port: int, target: str) -> None:
    n = int(h.headers.get('Content-Length') or 0)
    data = h.rfile.read(n) if n else None
    headers = {k: v for k, v in h.headers.items() if k.lower() not in HOP}
    headers['Cookie'] = lab_cookies(h.headers.get('Cookie') or '')
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
    try:
        conn.request(method, target, body=data, headers=headers)
        r = conn.getresponse()
    except OSError as e:
        conn.close()
        h.send(502, '{"ok": false, "out": "the lab did not answer: %s"}' % type(e).__name__)
        return
    try:
        h.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in HOP:
                h.send_header(k, v)
        if r.getheader('Content-Length') is None:
            h.send_header('Connection', 'close')
            h.close_connection = True
        h.end_headers()
        while chunk := r.read1(65536):
            h.wfile.write(chunk)
            h.wfile.flush()
    except OSError:
        h.close_connection = True
    finally:
        conn.close()

