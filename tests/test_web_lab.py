"""The run page's lab relay (agent_runner/web_lab.py).

B1095: it hands the lab its own token, also when Runner Home swapped it for the run's.
F764: the lab is agent-lab, found at [lab] path (default ~/repos/agent-lab), started as `python3 -m lab --adapter
adapters/agent_runner --chat --port 0`; checked here with a fake agent-lab folder.
"""
import http.client
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['XDG_CONFIG_HOME'] = tempfile.mkdtemp(prefix='web-lab-config-')

from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_lab  # noqa: E402

bad = 0


def check(got, want, what):
    global bad
    if got != want:
        bad += 1
        print(f'FAIL {what}: {got!r} != {want!r}')
    else:
        print(f'ok   {what}')


check(web_lab.target('/lab/x/', 't=lab'), '/?t=lab', 'the page\'s own t=lab')
check(web_lab.target('/lab/x/', 't=RUNTOKEN'), '/?t=lab', 'Home\'s run token is replaced')
check(web_lab.target('/lab/x/', 't=RUNTOKEN&a=1'), '/?t=lab&a=1', 'other words stay')
check(web_lab.target('/lab/x/lab/print', ''), '/lab/print', 'no query, none added')
check(web_lab.target('/lab/x/events', 'since=3'), '/events?since=3', 'no t, none added')

# A fake agent-lab: `python3 -m lab` prints its URL like the real one and answers /lab/chat and /lab/print.
FAKE_MAIN = r'''
import os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
args = sys.argv[1:]
assert args[args.index('--adapter') + 1].endswith('adapters/agent_runner') and '--chat' in args, args
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith('/lab/chat'):
            body = ("<div id=\"chat\"></div><iframe src=\"/?t=lab\"></iframe><script>fetch('/lab/print')</script>"
                    "<i id=\"co\">" + os.environ.get('AGENT_RUNNER_CHECKOUT', '') + "</i>").encode()
        elif self.path == '/cookies':
            body = (self.headers.get('Cookie') or '').encode()
        elif self.path == '/lab/print':
            body = b'abcdef123'
        elif self.path.startswith('/?t='):
            body = b'<html>' + self.path.encode() + b'</html>'
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers()
        self.wfile.write(body)
srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
print('lab chat: http://127.0.0.1:%d/lab/chat?t=lab' % srv.server_address[1], flush=True)
srv.serve_forever()
'''

TOKEN = 'labtesttoken'
srv = W.serve(TOKEN, 0, '127.0.0.1', snap=lambda: {})
PORT = srv.server_address[1]


def get(path, headers=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=40)
    c.request('GET', path, headers=headers or {})
    r = c.getresponse()
    data = r.read()
    c.close()
    return r, data


try:
    with tempfile.TemporaryDirectory() as d:
        lab = Path(d) / 'agent-lab'
        (lab / 'lab').mkdir(parents=True)
        (lab / 'lab' / '__init__.py').write_text('')
        (lab / 'lab' / '__main__.py').write_text(FAKE_MAIN)
        (lab / 'adapters' / 'agent_runner').mkdir(parents=True)
        (lab / 'adapters' / 'agent_runner' / 'adapter.py').write_text('ADAPTER = None\n')

        S.C = SimpleNamespace(root=ROOT, raw={'ui': {}, 'lab': {'path': str(Path(d) / 'missing')}})
        check(get(f'/lab/here?t={TOKEN}')[1], b'{"lab": false}', 'no agent-lab at [lab] path: no lab')
        check(get(f'/lab?t={TOKEN}')[0].status, 404, 'nor a lab page')

        S.C = SimpleNamespace(root=ROOT, raw={'ui': {}, 'lab': {'path': str(lab)}})
        check(web_lab.lab_dir(), lab, '[lab] path is where agent-lab is')
        check(get('/lab')[0].status, 403, 'the lab needs the token')
        check(get(f'/lab/here?t={TOKEN}')[1], b'{"lab": true}', 'agent-lab found: the Tools page shows the lab')
        r, b = get(f'/lab?t={TOKEN}')
        page = b.decode()
        check(r.status, 200, 'the lab chat page comes back through the run page')
        check(("'lab/x/lab/print'" in page, 'src="lab/x/?t=' in page), (True, True), 'its addresses are under lab/x')
        check(f'<i id="co">{ROOT}</i>' in page, True, 'the lab is given this checkout')
        cookie = (r.getheader('Set-Cookie') or '').split(';')[0]
        r, b = get('/lab/x/lab/print', {'Cookie': cookie})
        check((r.status, b), (200, b'abcdef123'), 'the reload print passes through')
        r, b = get(f'/lab/x/?t={TOKEN}', {'Cookie': cookie})
        check((r.status, b), (200, b'<html>/?t=lab</html>'), 'the framed page gets the lab\'s token')
        r, b = get('/lab/x/cookies', {'Cookie': f'{cookie}; lab_frame=1; other=x'})
        check(b, b'lab_t=lab; lab_frame=1', 'the lab gets its own cookies only, never the run page\'s')
        check(get('/lab/x/lab/print', {'Cookie': f'{web_lab.COOKIE}=wrong'})[0].status, 403, 'a wrong cookie is refused')
        web_lab.stop_all()

    S.C = SimpleNamespace(root=ROOT, raw={'ui': {}})
    check(web_lab.lab_dir(), Path.home() / 'repos' / 'agent-lab', 'default: ~/repos/agent-lab')
    with tempfile.TemporaryDirectory() as d:
        S.C = SimpleNamespace(root=Path(d), raw={'ui': {}})
        check(web_lab.here(), False, 'another project has no lab')
finally:
    web_lab.stop_all()
    srv.stop()

js = (ROOT / 'agent_runner/page/150-shared.js').read_text()
tools = (ROOT / 'agent_runner/page/130-tools.js').read_text()
check(('labHTML()' in tools, "S.lab?card(" in js, "tq('lab/here')" in js), (True, True, True),
      'the Lab link is on Tools, only when the project has it')
sys.exit(1 if bad else 0)
