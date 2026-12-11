"""T54 (B1055's skipped check): on the real run page in headless Chromium, pressing 'Tried them all' on the Try these by
hand card closes it, and a reload does not bring it back.

    python3 tests/test_web_by_hand_press.py      (skipped without Chromium)
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from _check import check, eq, report
from _web import fake_repo, in_tmp  # noqa: E402

from agent_runner import outcome, shot  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402

FIND = """(() => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.trim() == %s
  && b.offsetParent); if (!b) return false; b.click(); return true })()"""
SHOWN = """[...document.querySelectorAll('button')].some(b => b.textContent.trim() == %s && b.offsetParent)"""


def _until(f, limit: float = 20) -> bool:
    end = time.monotonic() + limit
    while time.monotonic() < end:
        try:
            if f():
                return True
        except OSError:
            pass
        time.sleep(0.3)
    return False


def test_press_and_reload(tmp: Path) -> None:
    exe = shot.browser()
    if not exe:
        print('  (no Chromium here: the press check is skipped)')
        return
    repo = fake_repo(tmp)
    done = repo / 'plan' / 'DONE.md'
    done.write_text(done.read_text(encoding='utf-8') + '- [x] **B9** Fixed thing\n', encoding='utf-8')
    outcome.on_done(S.C, 'B9', 'B9 Fixed thing', outcome.from_flags(skipped=['tap it on the iPhone'], by=['device']))
    check([r for r in outcome.asks(S.C) if r[1] == 'outcome-by-hand'], 'the by-hand list is under Needs you')
    from agent_runner import ui_model, watch_usage, web_snapshot  # noqa: F401 - loaded first, so init points them at the repo too
    S.init(repo)
    watch_usage.C = S.C  # not in state's FAMILY: it keeps the C it was loaded with
    eq([n['id'] for n in web_snapshot.run_snapshot().get('needs', [])], ['outcome-by-hand'], 'the run page has its card')
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1')
    url = f'http://127.0.0.1:{srv.server_address[1]}/?t={token}'
    name = json.dumps(outcome.HAND_ANSWER)
    import os
    import subprocess
    import tempfile
    import urllib.request
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        proc = subprocess.Popen([exe, *shot.flags(390, 900, False), f'--user-data-dir={d}/prof',
                                 '--remote-debugging-port=0', 'about:blank'],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tab = None
        try:
            port = shot.devtools_port(os.path.join(d, 'prof'), proc)
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
                page = [t for t in json.load(r) if t.get('type') == 'page'][0]
            tab = shot.Tab(page['webSocketDebuggerUrl'])
            tab.call('Page.navigate', url=url)
            check(_until(lambda: tab.eval(SHOWN % name)), 'the page shows the Tried them all button')
            check(tab.eval(FIND % name), 'it is pressed')
            closed = _until(lambda: not [r for r in outcome.asks(S.C) if r[1] == 'outcome-by-hand'], 30)
            check(closed, 'the press closes the by-hand list')
            check(_until(lambda: not tab.eval(SHOWN % name)), 'the card goes from the page')
            tab.call('Page.reload')
            time.sleep(1)
            check(_until(lambda: tab.eval("document.readyState == 'complete' && !!document.querySelector('#top')")),
                  'the page loads again')
            time.sleep(3)
            eq(tab.eval(SHOWN % name), False, 'after a reload the card stays gone')
        finally:
            if tab:
                tab.close()
            proc.kill()
            proc.wait(timeout=10)
            srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_press_and_reload)]))
