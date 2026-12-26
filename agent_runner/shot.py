"""F643: `run shot <url-or-file> [--width 390] [--dark] [--out FILE]`: a headless chromium screenshot of a page
(the demo project's or the live run page) at a phone or desk width, and whether the page overflows sideways.

So a check like "390px and 1280px look right" is run on this machine, not skipped. Standard library only.

B993: chromium is driven over its DevTools protocol (a small WebSocket client below), not with --screenshot and
--virtual-time-budget: on a live run page, which holds its /events stream open, the virtual time never ran out and
chromium was killed at 120 s with no screenshot. Now the page loads, gets SETTLE seconds of real time, and is then
measured and shot, whatever streams it holds open."""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

BROWSERS = ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'chrome')
SETTLE = 2.5     # seconds of real time after load, for the page's first reads and fades
LOAD_WAIT = 20   # seconds at most for the page to load
SHOW_WAIT = 20   # seconds at most for a --click or --wait element to appear (apart from the load, T225)
# Evaluated in the page: "<scroll width>|<window width>|<elements past the right edge>".
OVERFLOW_JS = """(function () {
  var w = innerWidth, d = document.documentElement, out = [];
  document.querySelectorAll('body *').forEach(function (e) {
    var r = e.getBoundingClientRect();
    if (r.width && r.right > w + 1 && out.length < 8)
      out.push((e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
                (typeof e.className == 'string' && e.className ? '.' + e.className.trim().split(/\\s+/).join('.') : '')) +
               ' ' + Math.round(r.right) + 'px');
  });
  return d.scrollWidth + '|' + w + '|' + out.join(';');
})()"""


def browser() -> str | None:
    """The headless browser this machine has, or None."""
    for name in BROWSERS:
        if path := shutil.which(name):
            return path
    return None


def url_of(where: str) -> str:
    if re.match(r'^[a-z]+://', where):
        return where
    return 'file://' + os.path.abspath(where)


def flags(width: int, height: int, dark: bool) -> list[str]:
    f = ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', f'--window-size={width},{height}']
    if dark:
        f += ['--force-dark-mode', '--blink-settings=preferredColorScheme=0']
    return f


def parse(dom: str) -> tuple[int, int, list[str]] | None:
    m = re.fullmatch(r'(\d+)\|(\d+)\|(.*)', dom, re.S)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), [x for x in m.group(3).split(';') if x]


class Tab:
    """One page of a headless chromium, over the DevTools protocol's WebSocket."""

    def __init__(self, ws_url: str, timeout: float = 30):
        m = re.match(r'ws://([^/:]+):(\d+)(/.*)', ws_url)
        if not m:
            raise OSError(f'not a DevTools address: {ws_url}')
        self.sock = socket.create_connection((m.group(1), int(m.group(2))), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET {m.group(3)} HTTP/1.1\r\nHost: {m.group(1)}:{m.group(2)}\r\nUpgrade: websocket\r\n'
                           f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        head = b''
        while b'\r\n\r\n' not in head:
            got = self.sock.recv(4096)
            if not got:
                raise OSError('DevTools closed the connection')
            head += got
        if b' 101 ' not in head.split(b'\r\n', 1)[0]:
            raise OSError('DevTools refused the WebSocket: ' + head.split(b'\r\n', 1)[0].decode('latin-1'))
        self.buf = head.split(b'\r\n\r\n', 1)[1]
        self.n = 0

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            got = self.sock.recv(1 << 16)
            if not got:
                raise OSError('DevTools closed the connection')
            self.buf += got
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _frame(self) -> tuple[int, bytes]:
        b0, b1 = self._read(2)
        n = b1 & 0x7f
        if n == 126:
            n = struct.unpack('>H', self._read(2))[0]
        elif n == 127:
            n = struct.unpack('>Q', self._read(8))[0]
        mask = self._read(4) if b1 & 0x80 else b''
        data = self._read(n)
        if mask:
            data = bytes(c ^ mask[i % 4] for i, c in enumerate(data))
        return b0, data

    def _message(self) -> str:
        parts = []
        while True:
            b0, data = self._frame()
            op = b0 & 0x0f
            if op == 8:
                raise OSError('DevTools closed the connection')
            if op in (9, 10):  # ping, pong
                continue
            parts.append(data)
            if b0 & 0x80:
                return b''.join(parts).decode('utf-8', 'replace')

    def _send(self, text: str) -> None:
        data, mask = text.encode(), os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                                bytes([0x80 | 126]) + struct.pack('>H', n) if n < 65536 else
                                bytes([0x80 | 127]) + struct.pack('>Q', n))
        self.sock.sendall(head + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))

    def call(self, method: str, **params) -> dict:
        """Send one command and return its result (events that come between are dropped)."""
        self.n += 1
        self._send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self._message())
            if msg.get('id') == self.n:
                if 'error' in msg:
                    raise OSError(f'{method}: {msg["error"].get("message")}')
                return msg.get('result', {})

    def eval(self, expr: str):
        return self.call('Runtime.evaluate', expression=expr, returnByValue=True).get('result', {}).get('value')

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def devtools_port(prof: str, proc: subprocess.Popen, wait: float = 20) -> int:
    """The port chromium wrote to its profile's DevToolsActivePort once it listens."""
    path, end = os.path.join(prof, 'DevToolsActivePort'), time.monotonic() + wait
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise OSError(f'chromium ended at start (exit {proc.returncode})')
        try:
            with open(path, encoding='utf-8') as fh:
                line = fh.readline().strip()
            if line.isdigit():
                return int(line)
        except OSError:
            pass
        time.sleep(0.1)
    raise OSError('chromium did not open its DevTools port')


def capture(url: str, out: str | None, width: int, height: int, dark: bool = False,
            exe: str | None = None, settle: float = SETTLE, clicks: list[str] | None = None,
            wait: str | None = None) -> tuple[int, int, list[str]] | None:
    """Load the page, let it settle, write the screenshot to `out` (when given) and return
    (the page's scroll width, the window width, the elements past the right edge), or None if unread."""
    exe = exe or browser()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # chromium's children may still write
        prof = os.path.join(tmp, 'prof')
        proc = subprocess.Popen([exe, *flags(width, height, dark), f'--user-data-dir={prof}',
                                 '--remote-debugging-port=0', 'about:blank'],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tab = None
        try:
            port = devtools_port(prof, proc)
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
                pages = [t for t in json.load(r) if t.get('type') == 'page']
            if not pages:
                raise OSError('chromium has no page open')
            tab = Tab(pages[0]['webSocketDebuggerUrl'])
            tab.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=False)
            if dark:
                tab.call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
            tab.call('Page.navigate', url=url)
            end, loaded = time.monotonic() + LOAD_WAIT, False
            while time.monotonic() < end and not loaded:
                try:  # until the new page has committed (not about:blank) and loaded; navigating can fail an eval
                    loaded = bool(tab.eval("location.href != 'about:blank' && document.readyState == 'complete'"))
                except OSError:
                    pass
                if not loaded:
                    time.sleep(0.2)
            if not loaded:
                raise OSError(f'the page did not load in {LOAD_WAIT} s')
            time.sleep(settle)
            for sel in clicks or []:  # F467b: open a dialog or menu before the shot
                if not wait_for(tab, sel, 'present'):
                    raise OSError(f'nothing to click: no {sel} on the page')
                tab.eval(f'document.querySelector({json.dumps(sel)}).click()')
                time.sleep(0.3)
            if wait and not wait_for(tab, wait, 'shown'):
                raise OSError(f'{wait} did not show in {SHOW_WAIT} s')
            if clicks or wait:
                time.sleep(0.5)  # for its opening fade
            got = parse(str(tab.eval(OVERFLOW_JS) or ''))
            if out:
                png = tab.call('Page.captureScreenshot', format='png').get('data', '')
                with open(out, 'wb') as fh:
                    fh.write(base64.b64decode(png))
            return got
        finally:
            if tab:
                tab.close()
            proc.kill()
            proc.wait(timeout=10)


def wait_for(tab: Tab, sel: str, how: str, limit: float | None = None) -> bool:
    """F467b: whether an element matching `sel` is on the page ('present') or also takes room ('shown') in time."""
    q = f'document.querySelector({json.dumps(sel)})'
    expr = f'!!{q}' if how == 'present' else f'(function(e){{return !!e && e.getClientRects().length > 0}})({q})'
    end = time.monotonic() + (SHOW_WAIT if limit is None else limit)
    while time.monotonic() < end:
        try:
            if tab.eval(expr):
                return True
        except OSError:
            pass
        time.sleep(0.2)
    return False


def screenshot(url: str, out: str, width: int, height: int, dark: bool = False, exe: str | None = None) -> bool:
    capture(url, out, width, height, dark, exe)
    return os.path.exists(out)


def measure(url: str, width: int, dark: bool = False, exe: str | None = None) -> tuple[int, int, list[str]] | None:
    """(the page's scroll width, the window width, the elements past the right edge), or None if unread."""
    return capture(url, None, width, 900, dark, exe)


USAGE = 'run shot <url-or-file> [--width 390] [--height 900] [--dark] [--out FILE] [--click SELECTOR]... [--wait SELECTOR]'


def cmd_shot(argv: list[str]) -> int:
    """Prints where the screenshot is and `overflow: none` or what sticks out; exit 1 on overflow."""
    where, width, height, dark, out = None, 390, 900, False, None
    clicks, wait = [], None
    it = iter(argv)
    try:
        for a in it:
            if a == '--width':
                width = int(next(it))
            elif a == '--height':
                height = int(next(it))
            elif a == '--dark':
                dark = True
            elif a == '--click':
                clicks.append(next(it))
            elif a == '--wait':
                wait = next(it)
            elif a == '--out':
                out = next(it)
            elif a in ('-h', '--help'):
                print(USAGE)
                return 0
            elif where is None and not a.startswith('-'):
                where = a
            else:
                raise ValueError(a)
    except (StopIteration, ValueError):
        print(USAGE, file=sys.stderr)
        return 2
    if where is None:
        print(USAGE, file=sys.stderr)
        return 2
    exe = browser()
    if not exe:
        print('shot: no chromium or chrome on this machine (install chromium)', file=sys.stderr)
        return 3
    url = url_of(where)
    out = out or os.path.join(tempfile.gettempdir(), f'shot-{width}{"-dark" if dark else ""}.png')
    try:
        if os.path.exists(out):
            os.remove(out)  # a file left by an earlier run is no screenshot of this one
        got = capture(url, out, width, height, dark, exe, clicks=clicks, wait=wait)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f'screenshot: not taken ({e})', file=sys.stderr)
        return 1
    if os.path.exists(out):
        print(f'screenshot: {out} ({width}x{height}{", dark" if dark else ""})')
    else:
        print('screenshot: not taken', file=sys.stderr)
        return 1
    if got is None:
        print('overflow: not measured (the page did not finish loading)', file=sys.stderr)
        return 1
    scroll, win, past = got
    if scroll <= win and not past:
        print(f'overflow: none (page {scroll}px in {win}px)')
        return 0
    print(f'overflow: page {scroll}px wide in a {win}px window')
    for p in past:
        print(f'  past the edge: {p}')
    return 1
