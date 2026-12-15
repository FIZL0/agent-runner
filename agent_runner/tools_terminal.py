"""F466d: the Tools page's terminal, so a person on a phone can run a command on this machine without a terminal here.

It rides POST /tools (`devices.post`), so it opens only over https or loopback with the page token (`devices.channel`,
checked by web.py before any op runs); over plain http from another host it is refused like a secret.
A shell runs as the runner's OS user, in the project's main checkout or $HOME, as the person picks.

Agents cannot reach it: there is no CLI to attach, and no transcript: what is typed and shown lives only in this
process's memory (the last OUT_MAX bytes of output) and is never logged, so it never reaches run.log, a chat or a push.
A terminal closes when its page stops asking for output (the tab closed: GONE seconds), after IDLE seconds with
nothing typed, or with 'End every terminal'.

F538: with ttyd here, the shell runs under a ttyd of its own (127.0.0.1, a free port, base path /tool-ID) and the sheet
shows ttyd's xterm.js page, served by web.py under /t/KEY/tool-ID/ (`serve`, held to the same https-or-loopback rule).
ttyd keeps no output either. Its WebSocket is counted (`_Frames`): a frame of ttyd input is typing, an open one keeps
the terminal seen. Without ttyd, the pty and the polled box above (POSIX only).
"""
from __future__ import annotations

import os
import secrets
import signal
import sys
import threading
import time
from pathlib import Path

from agent_runner.devices import Refused

IDLE = 15 * 60  # s with nothing typed
GONE = 45  # s with no page asking for its output: the tab is closed
OUT_MAX = 256 * 1024  # bytes of output kept, for the page to draw
IN_MAX = 4096  # bytes typed at once
MAX_OPEN = 4

_lock = threading.Lock()
_terms: dict[str, 'Term'] = {}
_sweeper: threading.Thread | None = None


class Term:
    def __init__(self, pid: int, fd: int, where: str):
        self.pid, self.fd, self.where = pid, fd, where
        self.out = bytearray()
        self.base = 0  # the offset of out[0] in everything the shell wrote
        self.typed = self.seen = time.monotonic()
        self.ended = False
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self) -> None:
        while True:
            try:
                b = os.read(self.fd, 4096)
            except OSError:
                b = b''
            with _lock:
                if not b:
                    self.ended = True
                    return
                self.out += b
                if len(self.out) > OUT_MAX:
                    cut = len(self.out) - OUT_MAX
                    del self.out[:cut]
                    self.base += cut

    def close(self) -> None:
        for sig in (signal.SIGHUP, signal.SIGKILL):
            try:
                os.killpg(self.pid, sig)
            except OSError:
                pass
        try:
            os.close(self.fd)
        except OSError:
            pass
        threading.Thread(target=_reap, args=(self.pid,), daemon=True).start()


class TtydTerm:
    """F538: a shell under its own ttyd; `conns` WebSockets open to it now."""

    def __init__(self, proc, port: int, where: str, auth: str = '', err=None):
        self.proc, self.port, self.where, self.auth = proc, port, where, auth
        self.err = err  # B1144: ttyd's stderr, an unnamed file, for why it ended
        self.typed = self.seen = time.monotonic()
        self.conns = 0

    @property
    def ended(self) -> bool:
        return self.proc.poll() is not None

    def why(self) -> str:
        """B1144: why ttyd ended, in a line: its exit code and the last thing it wrote."""
        return ended_why(self.proc.poll(), self.err)

    def close(self) -> None:
        p = self.proc

        def end() -> None:
            if p.poll() is None:
                p.terminate()  # ttyd hangs up its shells
                try:
                    p.wait(3)
                except Exception:  # noqa: BLE001 - it would not go
                    p.kill()
                    p.wait()
            if self.err is not None:
                self.err.close()
        threading.Thread(target=end, daemon=True).start()


class _Frames:
    """F538: reads the browser's WebSocket frames as they pass: `feed` says whether one was ttyd input (its first
    payload byte '0'), so a resize or a pong is not typing."""

    def __init__(self):
        self.buf, self.skip = bytearray(), 0

    def feed(self, data: bytes) -> bool:
        self.buf += data
        typed = False
        while self.buf:
            if self.skip:
                n = min(self.skip, len(self.buf))
                del self.buf[:n]
                self.skip -= n
                continue
            b = self.buf
            if len(b) < 2:
                break
            op, ln, i = b[0] & 15, b[1] & 127, 2
            if ln == 126:
                if len(b) < 4:
                    break
                ln, i = int.from_bytes(b[2:4], 'big'), 4
            elif ln == 127:
                if len(b) < 10:
                    break
                ln, i = int.from_bytes(b[2:10], 'big'), 10
            mask = b[i:i + 4] if b[1] & 128 else b'\0\0\0\0'
            i += 4 if b[1] & 128 else 0
            if len(b) < i + (1 if ln else 0):
                break
            if op in (1, 2) and ln and b[i] ^ mask[0] == 0x30:
                typed = True
            del b[:i]
            self.skip = ln
        return typed


class _Counted:
    """The browser side of the tunnel: what it sends is read through `_Frames`."""

    def __init__(self, f, t: TtydTerm):
        self.f, self.t, self.frames = f, t, _Frames()

    def read1(self, n: int) -> bytes:
        d = self.f.read1(n)
        now = time.monotonic()
        self.t.seen = now
        if d and self.frames.feed(d):
            self.t.typed = now
        return d


def ttyd() -> str:
    """The ttyd to run ('' when there is none); a test sets it."""
    from agent_runner import ui_model as U
    return U.find_ttyd()


def _shell_argv(cwd: Path) -> list[str]:
    if os.name == 'nt':
        return [os.environ.get('COMSPEC') or 'cmd.exe']
    return [os.environ.get('SHELL') or '/bin/sh', '-i']


# F679: the Tools terminal draws in JetBrains Mono Nerd Font when this device has it (prompt icons), else as sessions do
# F711 (concept K50): no quotes in the list (they reached ttyd broken, and xterm fell back to a serif), and it ends in
# monospace; the session's ar-box face is not on this page, so it is left out
NERD_FONT = "JetBrainsMono Nerd Font Mono,JetBrainsMono Nerd Font,JetBrains Mono,"


def tool_options(opts: list[str]) -> list[str]:
    """ttyd's options for a Tools terminal: the session's, with the Nerd Font first in its font list."""
    def font(v: str) -> str:
        rest = [f for f in v.split(',') if f.strip() and f.strip() != 'ar-box']
        if not rest or rest[-1].strip() != 'monospace':
            rest.append('monospace')
        return NERD_FONT + ','.join(rest)
    return ['fontFamily=' + font(o[len('fontFamily='):]) if o.startswith('fontFamily=') else o for o in opts]


def ended_why(code, err) -> str:
    """B1144: 'ttyd ended (exit N): <its last stderr line>' ('' while it runs). ttyd writes connections and errors
    there, never what is typed; the file has no name and goes with the terminal."""
    if code is None:
        return ''
    last = ''
    if err is not None:
        try:
            err.seek(0, 2)
            n = err.tell()
            err.seek(max(0, n - 2048))
            lines = [ln.strip() for ln in err.read().decode('utf-8', 'replace').splitlines() if ln.strip()]
            last = lines[-1] if lines else ''
        except (OSError, ValueError):
            pass
    return f'ttyd ended (exit {code})' + (f': {last[-200:]}' if last else '')


def _answers(port: int, tid: str, auth: str) -> bool:
    """B1144: does ttyd serve its page (not only take a connection)?"""
    import http.client
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
    try:
        conn.request('GET', f'/tool-{tid}/', headers={'Authorization': f'Basic {auth}'})
        r = conn.getresponse()
        r.read()
        return r.status == 200
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def _spawn_ttyd(exe: str, cwd: Path, tid: str):
    """ttyd on a free loopback port, with a login of its own only the run app sends (another process on this
    machine, an agent's too, cannot reach the shell by its port): (proc, port, its Basic login, its stderr).
    B1144: it is open only once ttyd serves its page; when it ends first, the error says why."""
    import base64
    import socket
    import subprocess as sp
    import tempfile
    from agent_runner import plat, session_frame
    cred = f'ar:{secrets.token_urlsafe(24)}'
    with socket.create_server(('127.0.0.1', 0)) as s:
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if not k.startswith(('AGENT_RUNNER', 'CLAUDE'))}
    env.update(PWD=str(cwd), HISTFILE=os.devnull)  # what is typed is kept nowhere
    argv = [exe, '-W', '-p', str(port), '-i', '127.0.0.1', '-b', f'/tool-{tid}', '-w', str(cwd),
            '-c', cred, *tool_options(session_frame.ttyd_options(session_frame.session_look())), *_shell_argv(cwd)]
    kw = {'creationflags': plat.CREATE_NO_WINDOW} if plat.WINDOWS else {'start_new_session': True}
    err = tempfile.TemporaryFile()
    proc = sp.Popen(argv, cwd=cwd, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=err, env=env, **kw)
    auth = base64.b64encode(cred.encode()).decode()
    end = time.monotonic() + 5
    while True:
        if proc.poll() is not None:
            raise Refused(f'the terminal could not open: {ended_why(proc.returncode, err)}')
        if _answers(port, tid, auth):
            break
        if time.monotonic() > end:
            proc.kill()
            proc.wait()
            raise Refused(f'the terminal could not open: ttyd did not answer in 5 s; {ended_why(proc.returncode, err)}')
        time.sleep(0.05)
    return proc, port, auth, err


# B1017: ttyd fits its rows once, before the line height and font settle, and again only on a window resize, so its
# rows can be taller than the frame and the cursor line sits below it. Refit whenever the drawn rows outgrow the
# viewport, when fonts load, and when the frame changes size (a resize, a phone's keyboard).
FIT_HEAD = b"""<script>(function(){var due=0,tried='';
function fit(){due=0;var t=window.term;if(t&&t.fit&&t.element&&t.element.offsetWidth){var was=t.rows+'x'+t.cols;t.fit();
if(t.rows+'x'+t.cols!==was&&t.rows)t.refresh(0,t.rows-1)}}
function soon(){if(!due)due=setTimeout(fit,30)}
function remeasure(){var t=window.term;if(t&&t.options){var f=t.options.fontFamily;t.options.fontFamily=f+',serif';t.options.fontFamily=f}soon()}
function over(){var t=window.term,e=t&&t.element;if(!e)return;var s=e.querySelector('.xterm-screen'),v=e.querySelector('.xterm-viewport');
if(s&&v&&s.offsetHeight>v.clientHeight+1&&tried!==t.rows+'x'+t.cols+'@'+v.clientHeight){tried=t.rows+'x'+t.cols+'@'+v.clientHeight;soon()}}
var hooked=null;function hook(){var t=window.term;if(!t||t===hooked)return;hooked=t;if(t.onRender)t.onRender(over);soon()}
addEventListener('load',function(){setInterval(function(){hook();over()},250);
if(document.fonts)document.fonts.ready.then(remeasure);var c=document.getElementById('terminal-container');
if(c&&window.ResizeObserver)new ResizeObserver(soon).observe(c)});
if(document.fonts&&document.fonts.addEventListener)document.fonts.addEventListener('loadingdone',soon);
addEventListener('resize',soon)})()</script>"""


def with_fit(page: bytes) -> bytes:
    """ttyd's page with FIT_HEAD after its <head>, so its rows always fit the frame."""
    i = page.find(b'<head>')
    at = i + len(b'<head>') if i >= 0 else 0
    return page[:at] + FIT_HEAD + page[at:]


def _page(handler, t: 'TtydTerm', target: str) -> None:
    """ttyd's page or a call of it, as ttyd answers, with no referrer sent on."""
    import http.client
    conn = http.client.HTTPConnection('127.0.0.1', t.port, timeout=10)
    try:
        conn.request('GET', target, headers={'Authorization': f'Basic {t.auth}'})
        r = conn.getresponse()
        code, data, ctype = r.status, r.read(), r.getheader('Content-Type') or 'text/plain'
    except (OSError, http.client.HTTPException) as e:
        return handler.send(502, f'<pre>The terminal did not answer: {e}</pre>', 'text/html; charset=utf-8')
    finally:
        conn.close()
    if ctype.startswith('text/html'):
        data = with_fit(data.replace(b'<head>', b'<head><meta name="referrer" content="no-referrer">', 1))
    handler.send(code, data, ctype)


def serve(handler, rest: str, name: str) -> None:
    """F538: answer web.py's /t/KEY/tool-ID/REST (its key checked): ttyd's page and calls, or its WebSocket. Over
    plain http from another host, or a WebSocket from another page, it is refused as the Tools page's POST is."""
    import json
    from agent_runner import devices, session_frame
    ws = 'websocket' in (handler.headers.get('Upgrade') or '').lower()
    if devices.channel(handler.client_address[0], handler.headers, write=ws, behind=True):
        return handler.send(403, json.dumps({'ok': False, 'out': 'the terminal opens only over https or here'}))
    with _lock:
        t = _terms.get(name[5:])
    if not isinstance(t, TtydTerm) or t.ended:
        import html
        why = gone_why(name[5:])
        return handler.send(404, f'<pre>That terminal has ended{": " + html.escape(why) if why else "."}</pre>',
                            'text/html; charset=utf-8')
    from urllib.parse import urlsplit
    query = urlsplit(handler.path).query
    target = f'/{name}/{rest}' + (f'?{query}' if query else '')
    if not ws:
        return _page(handler, t, target)
    t.conns += 1
    real = handler.rfile
    handler.rfile = _Counted(real, t)
    del handler.headers['Authorization']
    handler.headers['Authorization'] = f'Basic {t.auth}'
    try:
        session_frame.tunnel(handler, t.port, target, 'the Tools page')
    finally:
        handler.rfile = real
        t.conns -= 1
        t.seen = time.monotonic()


def _reap(pid: int) -> None:
    """Wait for the killed shell, so it leaves no zombie."""
    try:
        os.waitpid(pid, 0)
    except OSError:
        pass


def task_places(c) -> dict[str, Path]:
    """F679: the task worktrees a tab can open in: 'task:ID' -> its folder, read from git (a task/ID branch out)."""
    import subprocess
    from agent_runner import config
    try:
        r = subprocess.run(['git', 'worktree', 'list', '--porcelain'], cwd=str(config.main_checkout(c.root)),
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {}
    got, at = {}, None
    for line in r.stdout.splitlines():
        if line.startswith('worktree '):
            at = Path(line[9:])
        elif line.startswith('branch refs/heads/task/') and at and at.is_dir():
            got[f'task:{line[len("branch refs/heads/task/"):]}'] = at
    return got


def _folder(where: str, c) -> Path:
    if where.startswith('task:'):
        d = task_places(c).get(where)
        if not d:
            raise Refused(f'{where[5:]} has no worktree here now')
        return d
    if where == 'project':
        from agent_runner import config
        return config.main_checkout(c.root)
    return Path.home()


def _spawn(cwd: Path) -> tuple[int, int]:
    if os.name != 'posix':  # B976: no pty, SHELL or /dev/null on Windows; there the terminal runs under ttyd
        raise Refused('the plain terminal is not offered on Windows: ' + (_install() or 'install ttyd'))
    import pty
    shell = os.environ.get('SHELL') or '/bin/sh'
    env = {k: v for k, v in os.environ.items() if not k.startswith(('AGENT_RUNNER', 'CLAUDE'))}
    env.update(TERM='dumb', PWD=str(cwd), HISTFILE='/dev/null')  # what is typed is kept nowhere
    pid, fd = pty.fork()
    if pid == 0:  # pragma: no cover - the child
        try:
            os.chdir(cwd)
            os.execve(shell, [shell, '-i'], env)
        finally:
            os._exit(127)
    return pid, fd


def sweep(now: float | None = None) -> list[str]:
    """Close the terminals idle too long, whose page is gone, or whose shell ended; their ids."""
    now = time.monotonic() if now is None else now
    with _lock:
        out = [i for i, t in _terms.items() if now - t.typed > IDLE or
               (now - t.seen > GONE and not getattr(t, 'conns', 0)) or (t.ended and now - t.seen > 5)]
        gone = [_terms.pop(i) for i in out]
        for i, t in zip(out, gone):
            _note_gone(i, _swept_why(t, now))
    for i in out:  # B1144: in the runner's log too, so the reason outlives the short list above
        print(f'tools terminal {i} ended: {_gone.get(i, "")}', file=sys.stderr, flush=True)
    for t in gone:
        t.close()
    return out


_gone: dict[str, str] = {}  # B1144: why a terminal ended, by id, so its page says so instead of a bare reconnect


def _note_gone(tid: str, why: str) -> None:
    _gone[tid] = why
    while len(_gone) > 50:
        _gone.pop(next(iter(_gone)))


def _swept_why(t, now: float) -> str:
    if t.ended:
        return t.why() if isinstance(t, TtydTerm) else 'the shell has ended'
    if now - t.typed > IDLE:
        return f'it ended after {IDLE // 60} min with nothing typed'
    return f'it ended: no page was connected to it for {GONE} s'


def gone_why(tid: str) -> str:
    """B1144: why terminal `tid` ended ('' when unknown)."""
    with _lock:
        t = _terms.get(tid)
        return (t.why() if isinstance(t, TtydTerm) and t.ended else '') or _gone.get(tid, '')


def _sweeping() -> None:
    while True:
        time.sleep(10)
        sweep()


def _get(a: dict) -> Term:
    t = _terms.get(a.get('id') if isinstance(a.get('id'), str) else '')
    if not t:
        with _lock:
            why = _gone.get(a.get('id')) if isinstance(a.get('id'), str) else ''
        raise Refused(f'that terminal has ended: {why}' if why else 'that terminal has ended')
    return t


def live_frame(name: str) -> bool:
    """B903: is `name` (tool-ID) a Tools page terminal whose ttyd still runs, so its page can be shown?"""
    t = _terms.get(name.removeprefix('tool-')) if name.startswith('tool-') else None
    return isinstance(t, TtydTerm) and not t.ended


def op_open(a: dict, c) -> dict:
    global _sweeper
    exe = ttyd()
    if os.name != 'posix' and not exe:
        raise Refused('the terminal is not offered on Windows without ttyd: ' + (_install() or 'install ttyd'))
    sweep()
    w = a.get('where') if isinstance(a.get('where'), str) else ''
    where = w if w == 'project' or w.startswith('task:') else 'home'
    cwd = _folder(where, c)
    if not cwd.is_dir():
        raise Refused(f'{cwd} is not a folder here')
    with _lock:
        if len(_terms) >= MAX_OPEN:
            raise Refused(f'{MAX_OPEN} terminals are open already: end one first')
    tid = secrets.token_urlsafe(12)
    if exe:
        try:
            proc, port, auth, err = _spawn_ttyd(exe, cwd, tid)
        except OSError as e:
            raise Refused(f'ttyd did not start: {e}') from None
        t = TtydTerm(proc, port, where, auth, err)
    else:
        pid, fd = _spawn(cwd)
        t = Term(pid, fd, where)
    with _lock:
        _terms[tid] = t
        if _sweeper is None:
            _sweeper = threading.Thread(target=_sweeping, daemon=True)
            _sweeper.start()
    got = {'out': f'a terminal is open in {cwd}', 'id': tid, 'cwd': str(cwd), 'where': where}
    if exe:
        got['frame'] = f'tool-{tid}'  # the page shows t/KEY/tool-ID/
    elif cmd := _install():
        got['install'] = cmd
    return got


def _install() -> str:
    """The command that installs ttyd here, for a full terminal ('' when no package manager is found)."""
    from agent_runner import web  # its parts (web_snapshot) live in its namespace
    return web.ttyd_install_cmd()


def op_send(a: dict, c) -> dict:
    data = a.get('data') if isinstance(a.get('data'), str) else ''
    b = data.encode('utf-8')
    if len(b) > IN_MAX:
        raise Refused('that is too long to type at once')
    t = _get(a)
    if isinstance(t, TtydTerm):
        raise Refused('type in the terminal itself')
    t.typed = t.seen = time.monotonic()
    try:
        os.write(t.fd, b)
    except OSError:
        raise Refused('that terminal has ended') from None
    return {'out': ''}


def op_read(a: dict, c) -> dict:
    """The output since `at`; `at` comes back as where the next read starts."""
    sweep()
    t = _get(a)
    if isinstance(t, TtydTerm):  # it draws itself
        return {'out': t.why(), 'data': '', 'at': 0, 'ended': t.ended, 'idle': int(IDLE - (time.monotonic() - t.typed))}
    at = a.get('at') if isinstance(a.get('at'), int) and a.get('at') >= 0 else 0
    with _lock:
        t.seen = time.monotonic()
        start = max(at, t.base)
        data = bytes(t.out[start - t.base:])
        end = t.base + len(t.out)
    return {'out': '', 'data': data.decode('utf-8', 'replace'), 'at': end, 'ended': t.ended,
            'idle': int(IDLE - (time.monotonic() - t.typed))}


def op_close(a: dict, c) -> dict:
    with _lock:
        t = _terms.pop(a.get('id') if isinstance(a.get('id'), str) else '', None)
    if t:
        t.close()
    return {'out': 'the terminal has ended'}


def op_close_all(a: dict, c) -> dict:
    with _lock:
        ts = list(_terms.values())
        _terms.clear()
    for t in ts:
        t.close()
    return {'out': f'{len(ts)} terminal{"" if len(ts) == 1 else "s"} ended'}


def op_places(a: dict, c) -> dict:
    """F679: where a new tab can open: the project, home, and each task worktree."""
    tasks = sorted(task_places(c))
    return {'out': '', 'places': [{'where': 'project', 'label': 'Project'}, {'where': 'home', 'label': 'Home'},
                                  *({'where': w, 'label': w[5:]} for w in tasks)]}


def count() -> int:
    with _lock:
        return len(_terms)


OPS = {'term_open': op_open, 'term_send': op_send, 'term_read': op_read, 'term_close': op_close,
       'term_close_all': op_close_all, 'term_places': op_places}
