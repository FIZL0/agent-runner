"""B1164: a tool's ':PORT' web page through the run page, at <run page>/toolpage/<PORT>/<rest>.

From an https run page a phone cannot open http://<host>:PORT (the browser upgrades it, or the port is not served on
https), so the Tools page opens it here instead, on the run page's own origin. Only the port of a device's or a
runner.toml tool's ':PORT' page is passed on, to 127.0.0.1:PORT, as /<rest>. The first request carries the run page's
token (?t=); it sets a cookie, made from the token and never giving it away, that lets in the page's own requests.
The token is not passed on: the tool's page has its own (agent-lab's Lab takes none by default).

The tool's page must use relative addresses (as the run page itself does); root ones ('/x') miss the prefix.
"""
from __future__ import annotations

import hmac
import http.client
import re
from http.cookies import SimpleCookie
from urllib.parse import parse_qsl, urlencode, urlsplit

from agent_runner import state as S
HOP = {'connection', 'keep-alive', 'transfer-encoding', 'te', 'trailer', 'upgrade', 'proxy-authorization',
       'proxy-authenticate', 'host', 'cookie', 'x-token', 'authorization'}
COOKIE = 'ar_toolpage'
_PATH = re.compile(r'^/toolpage/(\d{1,5})(/.*)?$')


def key(token: str) -> str:
    return hmac.new(token.encode(), b'B1164 tool page', 'sha256').hexdigest()


def cookie_ok(h) -> bool:
    c = SimpleCookie()
    try:
        c.load(h.headers.get('Cookie') or '')
    except Exception:  # noqa: BLE001 - a bad cookie header lets nothing in
        return False
    got = c[COOKIE].value if COOKIE in c else ''
    return bool(got) and hmac.compare_digest(got.encode(), key(h.server.token).encode())


def ports(c=None) -> set[int]:
    """The ports of the ':PORT' pages of this project's runner.toml tools and of the devices."""
    from agent_runner import devices as D, page_port
    c = c if c is not None else S.C
    pages = [d.get('page') or '' for d in D.load().get('devices', {}).values() if isinstance(d, dict)]
    if c is not None:
        try:
            pages += [d.get('page') or '' for d in D.tool_pages(c).values()]
        except Exception:  # noqa: BLE001 - a broken runner.toml leaves the devices' pages
            pass
    return {p for page in pages if re.fullmatch(r':\d+', page.strip()) and (p := page_port.port_of(page))}


def target(rest: str, query: str) -> str:
    q = [(k, v) for k, v in parse_qsl(query, keep_blank_values=True) if k != 't']
    return (rest or '/') + (('?' + urlencode(q)) if q else '')


def route(h, method: str, path: str) -> bool:
    """Answer a /toolpage/<PORT>/ request on handler `h`; False when the path is not one."""
    m = _PATH.match(path)
    if not m:
        return False
    keyed = h.allowed()
    if not keyed and not cookie_ok(h):
        if method == 'POST':
            h.unread()
        h.refuse()
        return True
    port = int(m.group(1))
    if port not in ports():
        if method == 'POST':
            h.unread()
        h.send(404, '{"ok": false, "out": "no tool has that page"}')
        return True
    if keyed and not cookie_ok(h):
        h._toolpage_cookie = f'{COOKIE}={key(h.server.token)}; HttpOnly; SameSite=Lax; Path=/'
    _forward(_Cookied(h), method, port, target(m.group(2) or '/', urlsplit(h.path).query))
    return True


class _Cookied:
    """`h`, with the cookie added to the answer's headers once."""

    def __init__(self, h):
        self._h = h

    def __getattr__(self, k):
        return getattr(self._h, k)

    def __setattr__(self, k, v):
        if k == '_h':
            object.__setattr__(self, k, v)
        else:
            setattr(self._h, k, v)

    def end_headers(self):
        c = getattr(self._h, '_toolpage_cookie', '')
        if c:
            self._h.send_header('Set-Cookie', c)
            self._h._toolpage_cookie = ''
        self._h.end_headers()


def _forward(h, method: str, port: int, target: str) -> None:
    """Pass the request on to 127.0.0.1:PORT and stream its answer back (moved here from web_lab, B1383)."""
    n = int(h.headers.get('Content-Length') or 0)
    data = h.rfile.read(n) if n else None
    headers = {k: v for k, v in h.headers.items() if k.lower() not in HOP}
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
    try:
        conn.request(method, target, body=data, headers=headers)
        r = conn.getresponse()
    except OSError as e:
        conn.close()
        h.send(502, '{"ok": false, "out": "the page did not answer: %s"}' % type(e).__name__)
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
