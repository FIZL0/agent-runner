"""F709: the lab chat (tools/lab_chat.py) through the run page, at <run page>/lab.

The lab only listens on 127.0.0.1, so a phone never reaches it. The run page starts it on demand (agent-runner's own
checkout runs tools/lab_chat.py; F811: any other project runs the installed agent-lab on its adapter or its newest
concept page) and passes requests on to it, behind the run page's own token:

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
import shlex
import shutil
import subprocess as sp
import sys
import threading
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from agent_runner import state as S

LAB_TOKEN = 'lab'  # tools/lab.py's TOKEN
COOKIE = 'ar_lab'
SCRIPT = Path('tools') / 'lab_chat.py'
HOP = {'connection', 'keep-alive', 'transfer-encoding', 'te', 'trailer', 'upgrade', 'proxy-authorization',
       'proxy-authenticate', 'host', 'cookie', 'x-token', 'authorization'}
_lock = threading.Lock()
_lab: dict = {}  # root -> (Popen, port, the code's rev it started on)


def root() -> Path | None:
    r = getattr(S.C, 'root', None) if S.C else None
    return Path(r) if r else None


def own(r: Path) -> bool:
    """agent-runner's own checkout: it has tools/lab_chat.py and the package."""
    return (r / SCRIPT).is_file() and (r / 'agent_runner' / 'web.py').is_file()


LAB_HOME = Path.home() / 'repos' / 'agent-lab'  # agent-lab's checkout, where its adapters live


def adapter(r: Path) -> Path | None:
    """F811: the project's lab adapter: its own (lab/adapter.py, adapter.py), else agent-lab's adapters/<name>."""
    names = {r.name, r.name.replace('-', '_')}
    # B1172: agent-lab's own checkout keeps its adapter in adapters/agent_lab; its lab/adapter.py is the lab core
    for p in (*(r / 'adapters' / n / 'adapter.py' for n in sorted(names)), r / 'lab' / 'adapter.py',
              r / 'tools' / 'lab' / 'adapter.py', r / 'adapter.py',  # B1296a: iFizBox keeps it in tools/lab
              *(LAB_HOME / 'adapters' / n / 'adapter.py' for n in sorted(names))):
        if p.is_file():
            return p
    return None


def notes_dir(r: Path) -> Path:
    try:
        if S.C and Path(getattr(S.C, 'root', '')) == r:
            return S.C.notes('concepts', 'x').parent
    except Exception:  # noqa: BLE001 - no config: the default notes place
        pass
    return r / '.runner' / 'concepts'


def concept_page(r: Path) -> Path | None:
    """F811: the newest concept page this project keeps (<notes>/concepts/<ID>.html); a lab concept's comes first."""
    d = notes_dir(r)
    if not d.is_dir():
        return None
    pages = [p for p in d.glob('*.html') if not p.name.endswith('_sheet.html')]
    lab = [p for p in pages if p.with_suffix('.lab').is_file()]
    pick = lab or pages
    return max(pick, key=lambda p: p.stat().st_mtime) if pick else None


def own_tool(r: Path) -> bool:
    """B1296a: runner.toml has a [run.tools.lab] entry with a page: the project serves its own lab, so the built-in
    one stays hidden (its app uses root addresses like /api, which the /lab/x/ relay would break)."""
    try:
        if not S.C or Path(getattr(S.C, 'root', '')) != r:
            return False
        t = (S.C.run.get('tools') or {}).get('lab')
        return isinstance(t, dict) and bool(t.get('page'))
    except Exception:  # noqa: BLE001 - no config: no own lab tool
        return False


def here(r: Path | None = None) -> bool:
    """F811: every project has the lab when it has an adapter or a concept page; agent-runner's own checkout too."""
    r = r or root()
    return bool(r) and not own_tool(r) and (own(r) or adapter(r) is not None or concept_page(r) is not None)


STAMP = Path.home() / '.cache' / 'agent-runner' / 'agent-lab.rev'  # the checkout commit last installed
_tried: set = set()  # the commits an upgrade ran for in this process: once each, even when it failed


def lab_rev() -> str:
    """F817: agent-lab's newest version, its checkout's commit (agent-lab tags no releases); '' when unknown."""
    if not (LAB_HOME / 'pyproject.toml').is_file():
        return ''
    try:
        out = sp.run(['git', '-C', str(LAB_HOME), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                     stdin=sp.DEVNULL, timeout=20, check=False)
    except (OSError, sp.SubprocessError):
        return ''
    return out.stdout.strip() if out.returncode == 0 else ''


def upgrade_cmds() -> list[list[str]]:
    return [['uv', 'tool', 'install', '--force', '--reinstall', str(LAB_HOME)],
            [sys.executable, '-m', 'pip', 'install', '--user', '--upgrade', str(LAB_HOME)]]


def upgrade() -> bool:
    """F817: as [run] auto_upgrade does for agent-runner: reinstall agent-lab when its checkout is at a commit the
    installed one was not made from. True when it upgraded; a failed upgrade changes nothing, the lab still starts."""
    try:
        from agent_runner.watch_upgrade import AUTO_UPGRADE
        if not AUTO_UPGRADE[0]:
            return False
    except Exception:  # noqa: BLE001 - no setting: upgrade as by default
        pass
    rev = lab_rev()
    if not rev or rev in _tried:
        return False
    try:
        if STAMP.read_text(encoding='utf-8').strip() == rev:
            return False
    except OSError:
        pass
    _tried.add(rev)
    for cmd in upgrade_cmds():
        if not shutil.which(cmd[0]):
            continue
        try:
            r = sp.run(cmd, stdout=sp.DEVNULL, stderr=sp.DEVNULL, stdin=sp.DEVNULL, timeout=300, check=False)
        except (OSError, sp.SubprocessError):
            continue
        if r.returncode == 0:
            try:
                STAMP.parent.mkdir(parents=True, exist_ok=True)
                STAMP.write_text(rev + '\n', encoding='utf-8')
            except OSError:
                pass
            return True
    return False


def agent_lab() -> list[str] | None:
    """The installed agent-lab command, installed from its checkout on first use; None when there is none."""
    env = os.environ.get('AGENT_LAB')
    if env:
        return shlex.split(env)
    if exe := shutil.which('agent-lab'):
        upgrade()
        return [exe]
    if (LAB_HOME / 'pyproject.toml').is_file():
        for cmd in (['uv', 'tool', 'install', str(LAB_HOME)], [sys.executable, '-m', 'pip', 'install', '--user', str(LAB_HOME)]):
            if shutil.which(cmd[0]):
                try:
                    sp.run(cmd, stdout=sp.DEVNULL, stderr=sp.DEVNULL, stdin=sp.DEVNULL, timeout=300, check=False)
                except (OSError, sp.SubprocessError):
                    continue
                if exe := shutil.which('agent-lab') or next(
                        (str(p) for p in (Path.home() / '.local' / 'bin' / 'agent-lab',) if p.is_file()), None):
                    return [exe]
        return [sys.executable, '-m', 'lab']  # run from the checkout (cwd below)
    return None


def command(r: Path) -> tuple[list[str], Path] | None:
    """F811: the lab's command and its folder: the own lab chat, else agent-lab on the adapter or concept page."""
    if own(r):
        return [sys.executable, str(r / SCRIPT), '--port', '0'], r
    base = agent_lab()
    if not base:
        return None
    cwd = LAB_HOME if base[1:] == ['-m', 'lab'] else r
    if a := adapter(r):
        return [*base, '--adapter', str(a), '--chat', '--port', '0', '--no-update'], cwd
    if p := concept_page(r):
        return [*base, '--page', str(p), '--chat', '--port', '0', '--no-update'], cwd
    return None


def rev_of(r: Path) -> str:
    """B1189: the code a lab for `r` runs: the own lab chat's files (their sizes and times), else agent-lab's commit."""
    if own(r):
        parts = []
        for f in (r / SCRIPT, r / 'tools' / 'lab.py'):
            try:
                st = f.stat()
                parts.append(f'{f.name}:{st.st_size}:{st.st_mtime_ns}')
            except OSError:
                pass
        # B1213: the lab chat imports the checkout's agent_runner, so a new commit there is new lab code too
        try:
            out = sp.run(['git', '-C', str(r), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                         stdin=sp.DEVNULL, timeout=20, check=False)
            if out.returncode == 0:
                parts.append(out.stdout.strip())
        except (OSError, sp.SubprocessError):
            pass
        return ' '.join(parts)
    return lab_rev()


def _kill(p) -> None:
    if p.poll() is None:
        p.kill()
        try:
            p.wait(5)
        except sp.TimeoutExpired:
            pass


def start(r: Path) -> int:
    """The lab's port, started now when it is not running; 0 when it does not start. B1189: a lab started on older
    code (another agent-lab commit, changed lab chat files) is upgraded and restarted, so an old one never piles up."""
    with _lock:
        p, port, was = _lab.get(r, (None, 0, ''))
        rev = rev_of(r)
        if p is not None and p.poll() is None:
            if rev == was or not rev:
                return port
            _kill(p)
            if not own(r):
                upgrade()
        _lab.pop(r, None)
        cmd = command(r)
        if not cmd:
            return 0
        try:
            p = sp.Popen(cmd[0], cwd=cmd[1], stdout=sp.PIPE, stderr=sp.DEVNULL, stdin=sp.DEVNULL, text=True)
        except OSError:
            return 0
        got: list[str] = []
        t = threading.Thread(target=lambda: got.append(p.stdout.readline()), daemon=True)
        t.start()
        t.join(20)
        line = got[0] if got else ''
        try:
            port = int(line.strip().rsplit(':', 1)[1].split('/')[0])
        except (IndexError, ValueError):
            _kill(p)  # B1213: reaped too, or it stays behind as a dead lab_chat process
            return 0
        if not _lab:
            atexit.register(stop_all)  # the lab ends with the run page
        _lab[r] = (p, port, rev)
        return port


def refresh() -> int:
    """B1189: the watch tick's look: restart each running lab whose code changed. The number restarted."""
    with _lock:
        stale = [r for r, (p, _, was) in _lab.items() if p.poll() is None and (rev := rev_of(r)) and rev != was]
    for r in stale:
        start(r)
    return len(stale)


def stop_all() -> None:
    with _lock:
        for p, _, _ in _lab.values():
            _kill(p)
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


def _page(h, port: int) -> bool:
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
    try:
        conn.request('GET', '/lab/chat')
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

