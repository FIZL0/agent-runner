#!/usr/bin/env python3
"""F643: `run shot` takes a headless screenshot and finds sideways overflow.

    python3 tests/test_shot.py     (skips the browser part when no chromium is installed)
"""
from __future__ import annotations

import contextlib
import http.server
import io
import tempfile
import threading
import time
from pathlib import Path

from _check import check, report

from agent_runner import shot

WIDE = '<html><head></head><body style="margin:0"><div id="wide" style="width:900px;height:20px"></div></body></html>'
FITS = ('<html><head><meta name="viewport" content="width=device-width"></head>'
        '<body style="margin:0"><p>fits</p></body></html>')


def test_parts() -> None:
    check(shot.parse('900|390|div#wide 900px') == (900, 390, ['div#wide 900px']), 'parse')
    check(shot.parse('') is None, 'parse: nothing read')
    check(shot.url_of('http://a/b') == 'http://a/b' and shot.url_of('x.html').startswith('file:///'), 'url_of')
    check('--force-dark-mode' in shot.flags(390, 900, True), 'dark flag')
    check(shot.cmd_shot([]) == 2, 'no page: usage')


def run_shot(args: list[str]) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = shot.cmd_shot(args)
    return code, out.getvalue()


def test_browser() -> None:
    if not shot.browser():
        print('no chromium here: browser part skipped')
        return
    with tempfile.TemporaryDirectory() as t:
        wide, fits = Path(t) / 'wide.html', Path(t) / 'fits.html'
        wide.write_text(WIDE, encoding='utf-8')
        fits.write_text(FITS, encoding='utf-8')
        png = Path(t) / 'w.png'
        code, said = run_shot([str(wide), '--width', '390', '--out', str(png)])
        check(code == 1 and 'overflow: page' in said and 'div#wide' in said, 'too wide page: overflow found', said)
        check(png.exists() and png.stat().st_size > 0, 'screenshot written', said)
        code, said = run_shot([str(fits), '--width', '390', '--dark', '--out', str(Path(t) / 'f.png')])
        check(code == 0 and 'overflow: none' in said, 'fitting page: no overflow', said)


DIALOG = ('<html><body><button id="open" onclick="document.getElementById(\'d\').showModal()">Open</button>'
          '<dialog id="d"><p>hello</p></dialog></body></html>')


def test_click_wait() -> None:
    """F467b: --click opens the dialog, --wait waits until it shows; without the click it never shows."""
    check(run_shot(['x.html', '--click'])[0] == 2, 'F467b: --click needs a selector')
    if not shot.browser():
        print('no chromium here: click part skipped')
        return
    with tempfile.TemporaryDirectory() as t:
        page = Path(t) / 'dialog.html'
        page.write_text(DIALOG, encoding='utf-8')
        png = Path(t) / 'd.png'
        code, said = run_shot([str(page), '--click', '#open', '--wait', 'dialog[open]', '--out', str(png)])
        check(code == 0 and png.exists(), 'F467b: dialog shot after the click', said)
        orig = shot.LOAD_WAIT
        shot.LOAD_WAIT = 2
        try:
            code, said = run_shot([str(page), '--wait', 'dialog[open]', '--out', str(png)])
            check(code == 1 and 'did not show' in said, 'F467b: no click, no dialog', said)
            code, said = run_shot([str(page), '--click', '#nope', '--out', str(png)])
            check(code == 1 and 'nothing to click' in said, 'F467b: missing click target', said)
        finally:
            shot.LOAD_WAIT = orig


class Live(http.server.BaseHTTPRequestHandler):
    """B993: a page that holds an /events stream open, as the live run page does."""
    def do_GET(self) -> None:
        if self.path == '/events':
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.end_headers()
            try:
                for _ in range(120):
                    self.wfile.write(b': ping\n\n')
                    self.wfile.flush()
                    time.sleep(0.5)
            except OSError:
                pass
            return
        body = FITS.replace('</body>', '<script>new EventSource("/events")</script></body>').encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a) -> None:
        pass


def test_live_stream() -> None:
    if not shot.browser():
        print('no chromium here: live page part skipped')
        return
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Live)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory() as t:
            png = Path(t) / 'live.png'
            start = time.monotonic()
            code, said = run_shot([f'http://127.0.0.1:{srv.server_address[1]}/', '--out', str(png)])
            took = time.monotonic() - start
            check(code == 0 and png.exists() and png.stat().st_size > 0, 'B993: page with an open stream shot', said)
            check(took < 60, f'B993: no wait for the stream to end ({took:.0f}s)')
    finally:
        srv.shutdown()


if __name__ == '__main__':
    raise SystemExit(report([test_parts, test_browser, test_click_wait, test_live_stream]))
