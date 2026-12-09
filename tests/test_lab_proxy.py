"""F709: the lab chat through the run page (agent_runner/web_lab.py)."""
import http.client
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['XDG_CONFIG_HOME'] = tempfile.mkdtemp(prefix='lab-proxy-config-')
from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_lab  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


TOKEN = 'labtesttoken'
srv = W.serve(TOKEN, 0, '127.0.0.1', snap=lambda: {})
PORT = srv.server_address[1]


def get(path, method='GET', headers=None, body=None, read=True):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=40)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    data = r.read() if read else r.read1(4096)
    c.close()
    return r, data


try:
    S.C = SimpleNamespace(root=ROOT, raw={'ui': {}})
    r, _ = get('/lab')
    check('the lab needs the token', r.status == 403)
    r, _ = get('/lab/x/lab/print')
    check('its inner addresses need the token or cookie too', r.status == 403)
    r, b = get(f'/lab/here?t={TOKEN}')
    check('agent-runner has the lab', b'true' in b)
    r, b = get(f'/lab?t={TOKEN}')
    page = b.decode()
    check('the lab page comes back', r.status == 200 and 'id="chat"' in page, )
    check('its addresses are under lab/x', "'lab/x/lab/print'" in page and "'/lab/" not in page and 'src="lab/x/?t=' in page)
    cookie = (r.getheader('Set-Cookie') or '').split(';')[0]
    check('it sets the lab cookie', cookie == f'{web_lab.COOKIE}={web_lab.lab_key(TOKEN)}' and TOKEN not in cookie)
    h = {'Cookie': cookie}
    r, b = get('/lab/x/lab/print', headers=h)
    check('the reload print passes through', r.status == 200 and len(b.strip()) >= 6)
    r, b = get('/lab/x/lab/chat/lines', headers=h)
    check('the chat lines pass through', r.status == 200 and b.strip().startswith(b'['))
    r, b = get('/lab/x/lab/chat/tap', 'POST', {**h, 'Content-Type': 'application/json'},
               b'{"path": "div#x", "text": "Hi", "width": 390}')
    check('a tap passes through', r.status == 200 and b'div#x' in b)
    sys.path.insert(0, str(ROOT / 'tools'))
    import lab
    r, b = get(f'/lab/x/events?t={lab.TOKEN}', headers=h, read=False)
    check('the live stream passes through', r.status == 200
          and (r.getheader('Content-Type') or '').startswith('text/event-stream'))
    r, b = get('/lab/x/?t=' + lab.TOKEN, headers=h)
    check('the framed run page passes through', r.status == 200 and b'<html' in b.lower())
    r, b = get('/lab/x/', headers={'Cookie': f'{web_lab.COOKIE}=wrong'})
    check('a wrong cookie is refused', r.status == 403)

    with tempfile.TemporaryDirectory() as d:
        S.C = SimpleNamespace(root=Path(d), raw={'ui': {}})
        r, b = get(f'/lab/here?t={TOKEN}')
        check('another project has no lab', b'false' in b)
        r, _ = get(f'/lab?t={TOKEN}')
        check('nor a lab page', r.status == 404)

    js = (ROOT / 'agent_runner/page/150-shared.js').read_text()
    tools = (ROOT / 'agent_runner/page/130-tools.js').read_text()
    check('the Lab link is on Devices, only when the project has it',
          'labHTML()' in tools and "S.lab?card(" in js and "tq('lab/here')" in js)
finally:
    web_lab.stop_all()
    srv.stop()

sys.exit(1 if fails else 0)
