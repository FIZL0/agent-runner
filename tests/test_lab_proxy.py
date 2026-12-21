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

    # B1189: a lab started on an older agent-lab commit is restarted; the same commit reuses it
    with tempfile.TemporaryDirectory() as d:
        proj = Path(d)
        fake = proj / 'fakelab.py'
        fake.write_text('import time\nprint("http://127.0.0.1:4242/", flush=True)\ntime.sleep(60)\n')
        saved = (web_lab.command, web_lab.rev_of, web_lab.upgrade)
        rev = ['aaa']
        ups = []
        web_lab.command = lambda r: ([sys.executable, str(fake)], r)
        web_lab.rev_of = lambda r: rev[0]
        web_lab.upgrade = lambda: ups.append(1) or True
        try:
            web_lab.stop_all()  # only this lab in the table
            web_lab.start(proj)
            p1 = web_lab._lab[proj][0]
            web_lab.start(proj)
            check('the same agent-lab commit reuses the running lab', web_lab._lab[proj][0] is p1 and not ups)
            rev[0] = 'bbb'
            web_lab.start(proj)
            p2 = web_lab._lab[proj][0]
            check('a new agent-lab commit restarts the lab, upgraded', p2 is not p1 and p1.wait(5) is not None and ups)
            rev[0] = 'ccc'
            check('the watch tick restarts a stale lab without it being opened',
                  web_lab.refresh() == 1 and web_lab._lab[proj][0] is not p2 and p2.wait(5) is not None)
        finally:
            web_lab.command, web_lab.rev_of, web_lab.upgrade = saved
            web_lab.stop_all()

    # T175: a real device page running the lab (a real keeper, a real git checkout) restarts on a new commit
    import subprocess as sp
    from agent_runner import device_page as DP
    home = Path(tempfile.mkdtemp(prefix='lab-home-'))
    pages = Path(tempfile.mkdtemp(prefix='lab-pages-'))
    git = ['git', '-C', str(home), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
    sp.run(['git', 'init', '-q', str(home)], check=True)
    (home / 'pyproject.toml').write_text('[project]\nname = "x"\n')
    sp.run([*git, 'add', '-A'], check=True)
    sp.run([*git, 'commit', '-qm', 'one'], check=True)
    saved_home, saved_up = web_lab.LAB_HOME, web_lab.upgrade
    web_lab.LAB_HOME, web_lab.upgrade = home, lambda: False
    d = pages / 'lab'
    d.mkdir()
    try:
        DP.start(d, 'sleep 60 # agent-lab --chat', home)
        pid1 = DP._record(d).get('pid')
        check('a device page running the lab is not stale on the same commit',
              DP.state(d) == 'running' and not DP.lab_stale(d) and DP.restart_stale_labs(pages) == 0)
        sp.run([*git, 'commit', '-q', '--allow-empty', '-m', 'two'], check=True)
        n = DP.restart_stale_labs(pages)
        rec = DP._record(d)
        check('a device page running the lab restarts after a new agent-lab commit',
              n == 1 and DP.state(d) == 'running' and rec.get('pid') != pid1
              and rec.get('lab_rev') == web_lab.lab_rev() and not DP.lab_stale(d))
    finally:
        DP.stop(d)
        web_lab.LAB_HOME, web_lab.upgrade = saved_home, saved_up

    js = (ROOT / 'agent_runner/page/150-shared.js').read_text()
    tools = (ROOT / 'agent_runner/page/130-tools.js').read_text()
    check('the Lab link is on Devices, only when the project has it',
          'labHTML()' in tools and "S.lab?card(" in js and "tq('lab/here')" in js)
finally:
    web_lab.stop_all()
    srv.stop()

sys.exit(1 if fails else 0)
