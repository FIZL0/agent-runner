#!/usr/bin/env python3
"""B1164: a tool's ':PORT' page opens from an https run page through the run page's own origin (/toolpage/PORT/).

    python3 tests/test_web_toolpage.py        (node, two local servers; a few seconds)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402

os.environ['AGENT_RUNNER_KEYRING'] = 'off'
from agent_runner import web as W, web_toolpage as TP  # noqa: E402

JS = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page' / '130-tools.js'

# the page side: pageAt in node, with an http and an https location
src = JS.read_text(encoding='utf-8')
line = next(ln for ln in src.splitlines() if ln.startswith('const pageAt='))
driver = ("const T='tok', tq=p=>p+(p.includes('?')?'&':'?')+'t='+encodeURIComponent(T);\n"
          "const out=[];for(const location of [{protocol:'http:',hostname:'box.ts.net',href:'http://box.ts.net:8770/?t=tok'},"
          "{protocol:'https:',hostname:'box.ts.net',href:'https://box.ts.net:8771/?t=tok'},"
          "{protocol:'https:',hostname:'box.ts.net',href:'https://home.ts.net/p/proj/?t=tok'}]){"
          + line + "out.push([pageAt(':8851'),pageAt('https://x/y'),pageAt(':8x')])}console.log(JSON.stringify(out))")
with tempfile.TemporaryDirectory() as d:
    (Path(d) / 'p.js').write_text(driver, encoding='utf-8')
    r = subprocess.run(['node', str(Path(d) / 'p.js')], capture_output=True, text=True, timeout=60)
eq(r.returncode, 0, 'node runs pageAt ' + r.stderr[-300:])
got = json.loads(r.stdout or '[]')
eq(got[0][0], 'http://box.ts.net:8851', 'an http run page opens the port itself')
eq(got[1][0], 'https://box.ts.net:8771/toolpage/8851/?t=tok', 'an https run page opens it through its own origin')
eq(got[2][0], 'https://home.ts.net/p/proj/toolpage/8851/?t=tok', 'under Runner Home too')
eq([g[1] for g in got], ['https://x/y'] * 3, 'a whole address stays')
eq([g[2] for g in got], [':8x'] * 3, 'a bad port stays (and is no link)')


# the server side: the run page passes /toolpage/PORT/ on to the tool, behind its token or cookie
class Tool(BaseHTTPRequestHandler):
    def do_GET(self):
        b = json.dumps({'path': self.path, 'cookie': self.headers.get('Cookie')}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


tool = ThreadingHTTPServer(('127.0.0.1', 0), Tool)
threading.Thread(target=tool.serve_forever, daemon=True).start()
tport = tool.server_address[1]
TP.ports = lambda c=None: {tport}
srv = W.serve('tok', 0, '127.0.0.1')
base = f'http://127.0.0.1:{srv.server_address[1]}'


def get(path, cookie=''):
    req = urllib.request.Request(base + path, headers={'Cookie': cookie} if cookie else {})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode(), r.headers.get('Set-Cookie') or ''
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), ''


st, body, ck = get(f'/toolpage/{tport}/?t=tok&a=1')
eq(st, 200, 'the token opens the tool page')
eq(json.loads(body)['path'], '/?a=1', 'passed on as /, without the run page token')
check(ck.startswith(TP.COOKIE + '='), 'it sets the tool page cookie')
eq(json.loads(body)['cookie'], None, 'no cookie is passed on')
st, body, _ = get(f'/toolpage/{tport}/api/x', ck.split(';')[0])
eq((st, json.loads(body)['path']), (200, '/api/x'), 'the cookie lets the page\'s own requests in')
eq(get(f'/toolpage/{tport}/api/x')[0], 403, 'no token, no cookie: refused')
eq(get(f'/toolpage/{tport}/api/x', TP.COOKIE + '=bad')[0], 403, 'a wrong cookie: refused')
eq(get('/toolpage/22/?t=tok')[0], 404, 'a port no tool has a page on is not passed on')
srv.shutdown()
tool.shutdown()
sys.exit(report([]))
