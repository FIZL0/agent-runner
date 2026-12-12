"""F773: the main-has-moved notice (branch_notice.html) on a branch's own section of Tasks in the run app
(agent_runner/web_lanes.py, page/146-lanes.js).

    python3 tests/test_web_lanes.py      (the browser part is skipped without Chromium)
    F773_SHOTS=DIR python3 tests/test_web_lanes.py   also keeps screenshots at 390 and 1280 in DIR
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from _check import check, eq, git, report
from _web import fake_repo, in_tmp  # noqa: E402

from agent_runner import shot  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_lanes as WL  # noqa: E402

PRESS = """(() => { const b = [...document.querySelectorAll('.branch-notice button')].find(b => b.textContent.trim() == %s
  && b.offsetParent); if (!b) return false; b.click(); return true })()"""
SHOWN = "!!([...document.querySelectorAll('.branch-notice')].find(e => e.offsetParent))"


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


def _repo(tmp: Path) -> Path:
    repo = fake_repo(tmp)
    git(repo, 'branch', 'lane/beta')
    for i in (1, 2):
        (repo / f'f{i}.txt').write_text(str(i))
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', f'main work {i}')
    S.init(repo)
    WL._CACHE['at'] = 0.0
    return repo


def test_rows(tmp: Path) -> None:
    repo = _repo(tmp)
    rows = WL.rows_for(repo, S.default_branch())
    eq([r['lane'] for r in rows], ['beta'], 'the lane main moved past has a row')
    eq([c['subject'] for c in rows[0]['commits']], ['main work 2', 'main work 1'], 'its commits, newest first')
    check('branch-notice' in rows[0]['html'] and 'Bring in all' in rows[0]['html'], 'the row carries the drawn notice')
    git(repo, 'branch', '-f', 'lane/beta', S.default_branch())
    eq(WL.rows_for(repo, S.default_branch()), [], 'a lane level with main has no notice')


def test_bring_in_refuses(tmp: Path) -> None:
    _repo(tmp)
    eq(WL.lane_bring_in('beta', 'one', [])['ok'], False, 'bring in one needs one commit')
    eq(WL.lane_bring_in('Bad Name', 'all', [])['ok'], False, 'a bad lane name is refused')
    eq(WL.lane_bring_in('beta', 'nope', [])['ok'], False, 'an unknown way is refused')


def _shoot(tab, out: str, width: int, dark: bool) -> None:
    tab.call('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=width < 800)
    tab.call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark' if dark else 'light'}])
    time.sleep(1)
    tab.eval("document.querySelector('.branch-notice').scrollIntoView({block:'center'})")
    time.sleep(0.5)
    wide = tab.eval('document.documentElement.scrollWidth > innerWidth')
    eq(wide, False, f'no sideways scroll at {width}')
    import base64
    data = tab.call('Page.captureScreenshot', format='png').get('data', '')
    Path(out).write_bytes(base64.b64decode(data))


def test_live_page(tmp: Path) -> None:
    exe = shot.browser()
    if not exe:
        print('  (no Chromium here: the live page check is skipped)')
        return
    repo = _repo(tmp)
    from agent_runner import ui_model, watch_usage, web_snapshot  # noqa: F401 - loaded first, so init points them at the repo too
    S.init(repo)
    watch_usage.C = S.C
    eq([r['lane'] for r in web_snapshot.run_snapshot().get('lanes', [])], ['beta'], 'the snapshot has the lane')
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1')
    url = f'http://127.0.0.1:{srv.server_address[1]}/?t={token}'
    shots = os.environ.get('F773_SHOTS', '')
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
            check(_until(lambda: tab.eval("document.readyState == 'complete' && typeof goView == 'function'")), 'the page loads')
            tab.eval("goView('plan')")
            check(_until(lambda: tab.eval(SHOWN)), 'Tasks shows the notice in the branch section')
            check(tab.eval("[...document.querySelectorAll('.workfold, .sec, button')].some(e => /Branch beta/.test(e.textContent))"),
                  'the section is named by the branch')
            if shots:
                _shoot(tab, os.path.join(shots, 'notice-390.png'), 390, False)
                _shoot(tab, os.path.join(shots, 'notice-1280.png'), 1280, False)
                _shoot(tab, os.path.join(shots, 'notice-1280-dark.png'), 1280, True)
            check(tab.eval(PRESS % json.dumps('Pick commits')), 'Pick commits is pressed')
            check(_until(lambda: tab.eval("!!document.querySelector('[data-lanepick] [data-lanesha]')")), 'it opens the checklist')
            if shots:
                _shoot(tab, os.path.join(shots, 'pick-390.png'), 390, False)
            check(tab.eval(PRESS % json.dumps('Bring in all')), 'Bring in all is pressed')
            todo = repo / 'plan' / 'TODO.md'
            check(_until(lambda: 'into branch beta (merge' in todo.read_text(encoding='utf-8'), 30),
                  'the press files the bring-in task on the plan')
        finally:
            if tab:
                tab.close()
            proc.kill()
            proc.wait(timeout=10)
            srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_rows), in_tmp(test_bring_in_refuses), in_tmp(test_live_page)]))
