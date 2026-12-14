"""B988: a concept page's plain https /pick link with target=_blank, inside a published artifact's sandboxed iframe,
opens and approves its option once (a double tap included).

The artifact sandbox is simulated: claude.ai shows a published page in an iframe from another origin with
`sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox ..."` (assumed from its artifact frame; the
real phone app was not tapped here). Without allow-popups the link opens nothing, which is why the page also shows
the link as copyable text.

    python3 tests/test_web_pick_sandbox.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from _check import check, eq, report

ARTIFACT = ('<!doctype html><html><body><a id="a" href="{link}" target="_blank">Pick B</a>'
            '<script>setTimeout(function(){{var a=document.getElementById("a");a.click();a.click()}},50)</script>'
            '</body></html>')
FRAME = '<!doctype html><html><body><iframe sandbox="{sandbox}" src="{src}"></iframe></body></html>'
CLAUDE = 'allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-downloads'


def test_tap_in_artifact_sandbox_approves_once():
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the tap check is skipped)')
        return
    from _web import fake_repo
    from agent_runner import plan_concepts
    from agent_runner import plan as P, state as S, ui_model as U, ui_model_actions as UA, web as W
    from _webpatch import WP
    with tempfile.TemporaryDirectory() as d, \
            mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME_CONFIG': str(Path(d) / 'no-home')}):
        fake_repo(Path(d))
        cid, build = plan_concepts.concept_shown('tabs or a drawer', 'https://claude.ai/artifact/k1', ['a.py'],
                                     todo=S.C.todo, done=S.C.done)
        copy = S.C.notes('concepts', f'{cid}.html')
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text('<h2>A: tabs</h2><p>x</p><h2>B: drawer</h2><p>y</p>', encoding='utf-8')
        answers: list[int] = []
        approves: list[list[str]] = []

        def real_run(argv):
            approves.append(argv)
            plan_concepts.approve(argv[2], argv[3], todo=S.C.todo)
            return 0, 'approved'

        class Run(BaseHTTPRequestHandler):  # the run page: only /pick
            def log_message(self, *a):
                pass

            def do_GET(self):
                q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
                if urlsplit(self.path).path != '/pick':  # the new tab's favicon
                    self.send_response(404)
                    self.end_headers()
                    return
                code, said = W.pick(q.get('id', ''), q.get('o', ''), q.get('k', ''))
                answers.append(code)
                body = W.pick_page(code, said)
                self.send_response(code)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        pages: dict[str, str] = {}

        class Claude(BaseHTTPRequestHandler):  # the artifact host: the frame page and the artifact itself
            def log_message(self, *a):
                pass

            def do_GET(self):
                body = pages.get(self.path.split('?')[0], '').encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        run_srv = ThreadingHTTPServer(('127.0.0.1', 0), Run)
        art_srv = ThreadingHTTPServer(('127.0.0.2', 0), Claude)  # another origin than the run page
        for s in (run_srv, art_srv):
            threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            port = run_srv.server_address[1]
            with WP(W, 'https_base', lambda https=None: f'http://127.0.0.1:{port}'):
                link = W.pick_links(cid, ['A', 'B'])[1]
            art = f'http://127.0.0.2:{art_srv.server_address[1]}'
            pages['/artifact'] = ARTIFACT.format(link=link)
            pages['/claude'] = FRAME.format(sandbox=CLAUDE, src=f'{art}/artifact')
            pages['/closed'] = FRAME.format(sandbox='allow-scripts', src=f'{art}/artifact')
            with mock.patch.object(UA, 'RUN', [real_run]):
                for name, want in (('closed', []), ('claude', [200, 409])):
                    answers.clear()
                    with tempfile.TemporaryDirectory() as tmp:
                        subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu',
                                        '--disable-popup-blocking',  # a script click stands in for a real tap
                                        f'--user-data-dir={tmp}/chrome', '--virtual-time-budget=4000', '--dump-dom',
                                        f'{art}/{name}'], capture_output=True, text=True, timeout=120)
                    eq(sorted(answers), want, f'{name} sandbox: the taps reach /pick as expected')
            eq(len(approves), 1, 'a double tap approves once')
            check(re.search(rf'\*\*{build}\*\* .*approved .*: B: drawer', S.C.todo.read_text(encoding='utf-8')),
                  'the build is open with option B noted')
        finally:
            run_srv.shutdown()
            art_srv.shutdown()


if __name__ == '__main__':
    raise SystemExit(report([test_tap_in_artifact_sandbox_approves_once]))
