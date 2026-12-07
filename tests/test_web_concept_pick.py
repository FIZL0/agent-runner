"""B981: a concept page's option buttons (/pick links) work in the run page's sandboxed copy.

    python3 tests/test_web_concept_pick.py
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from _check import check, eq, report

from agent_runner import concept_pick as C  # noqa: E402

STATIC = ('<!doctype html><html><head><title>K</title></head><body>'
          '<a id="a" href="/pick?c=CODE&o=a" target="_blank" rel="noreferrer">A</a>'
          '<a id="x" href="https://claude.ai/x" target="_blank">other</a>'
          '<script>setTimeout(function(){document.getElementById("a").click()},50)</script></body></html>')
DRAWN = ('<!doctype html><html><head></head><body><script>setTimeout(function(){var a=document.createElement("a");'
         'a.href="/pick?c=CODE&o=b";a.target="_blank";a.textContent="B";document.body.appendChild(a);a.click()},50)'
         '</script></body></html>')


def unit() -> None:
    out = C.local_copy(STATIC.encode()).decode()
    check('href="/pick?c=CODE&o=a" rel="noreferrer"' in out, 'the static pick link loses its target', out)
    check('href="https://claude.ai/x" target="_blank"' in out, 'other links keep theirs')
    check(out.index(C.PICK_SCRIPT) < out.index('<body>'), 'the click handler goes in the head')
    eq(C.local_copy(b'<p>x</p>').decode(), C.PICK_SCRIPT + '<p>x</p>', 'a page with no head still gets it')


def browser() -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the tap check is skipped)')
        return
    hits: list[str] = []
    pages = {'/static': STATIC, '/drawn': DRAWN, '/raw': STATIC}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split('?')[0]
            if path == '/pick':
                hits.append(self.path)
                body = b'picked'
            else:
                raw = pages.get(path, '').encode()
                body = raw if path == '/raw' else C.local_copy(raw)
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Content-Security-Policy', 'sandbox allow-scripts')  # as web.py serves a concept copy
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        for name, want in (('raw', 0), ('static', 1), ('drawn', 1)):
            hits.clear()
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--user-data-dir={tmp}/chrome',
                                '--virtual-time-budget=3000', '--dump-dom', f'{base}/{name}'],
                               capture_output=True, text=True, timeout=120)
            eq(len(hits), want, f'{name}: a tap on the option reaches /pick ({want} expected)')
    finally:
        srv.shutdown()


if __name__ == '__main__':
    raise SystemExit(report([unit, browser]))
