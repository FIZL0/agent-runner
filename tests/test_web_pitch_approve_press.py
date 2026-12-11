"""T89 (B1107's skipped check): on the real run page in headless Chromium, pressing Approve on a live pitch
approves only the changes the page showed; a change that joined the pitch after the page was drawn stays waiting.

    python3 tests/test_web_pitch_approve_press.py      (skipped without Chromium)
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from _check import check, eq, report
from _web import fake_repo, git, in_tmp  # noqa: E402

from agent_runner import pitch, shot  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner.config import _cfg  # noqa: E402

FIND = """(() => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.trim() == %s
  && b.offsetParent); if (!b) return false; b.click(); return true })()"""
SHOWN = """[...document.querySelectorAll('button')].some(b => b.textContent.trim() == %s && b.offsetParent)"""
OPEN = """(() => { const c = document.querySelector('[data-needopen="pitch1"]'); if (!c) return false; c.click();
  return true })()"""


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


def _change(tid: str, sha: str, base: str) -> dict:
    return {'key': f'{tid}@{sha[:12]}', 'id': tid, 'at': time.time() - 60, 'base': base, 'merged': sha,
            'title': f'{tid} change', 'before': '', 'after': '', 'files': [], 'waits': [], 'say': {},
            'subject': f'{tid} change', 'state': 'waiting', 'pitch': 'pitch1', 'how': '', 'why': '', 'undo': '',
            'err': ''}


def _repo(tmp: Path) -> tuple[Path, list[str]]:
    """A repo with approve to push on, a bare push remote, and two landed merges (F1, F2) not pushed yet."""
    repo = fake_repo(tmp)
    (repo / 'runner.toml').write_text('[run]\napprove = true\n\n[git]\npush = "origin"\npush_merge = true\n',
                                      encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'approve on')
    git(tmp, 'init', '-q', '--bare', str(tmp / 'origin.git'))
    git(repo, 'remote', 'add', 'origin', str(tmp / 'origin.git'))
    git(repo, 'push', '-q', 'origin', 'HEAD')
    git(repo, 'fetch', '-q', 'origin')
    shas = [git(repo, 'rev-parse', 'HEAD').strip()]
    for tid in ('F1', 'F2'):
        (repo / f'{tid}.txt').write_text(tid, encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', f'{tid} change')
        shas.append(git(repo, 'rev-parse', 'HEAD').strip())
    _cfg.cache_clear()  # fake_repo's S.init read the settings before runner.toml was there
    S.init(repo)
    return repo, shas


def test_press_approve(tmp: Path) -> None:
    exe = shot.browser()
    if not exe:
        print('  (no Chromium here: the press check is skipped)')
        return
    repo, (base, f1, f2) = _repo(tmp)
    check(pitch.on(), 'approve to push is on')
    store = {'next': 2, 'pitches': [{'id': 'pitch1', 'at': time.time() - 60, 'url': '', 'said': True}],
             'changes': [_change('F1', f1, base)]}
    pitch.store_file().write_text(json.dumps(store), encoding='utf-8')
    from agent_runner import ui_model, watch_usage, web_snapshot  # noqa: F401 - loaded first, so init points them at the repo too
    S.init(repo)
    watch_usage.C = S.C
    drawn = web_snapshot.run_snapshot()  # the page as drawn: F1 alone in the pitch
    eq([n['id'] for n in drawn.get('needs', []) if n.get('label') == 'PITCH'], ['pitch1'], 'the pitch is under Needs you')
    store['changes'].append(_change('F2', f2, f1))  # F2 joins the pitch after the page was drawn
    pitch.store_file().write_text(json.dumps(store), encoding='utf-8')
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1', snap=lambda: drawn)
    url = f'http://127.0.0.1:{srv.server_address[1]}/?t={token}'
    name = json.dumps('Approve')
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
            check(_until(lambda: tab.eval(OPEN)), 'the pitch card is on the page and opens')
            check(_until(lambda: tab.eval(SHOWN % name)), 'the page shows the Approve button')
            check(tab.eval(FIND % name), 'Approve is pressed')
            states = lambda: {x['id']: x['state'] for x in pitch.read()['changes']}  # noqa: E731
            check(_until(lambda: states()['F1'] != 'waiting', 30), 'the press settles F1', states())
            eq(states(), {'F1': 'pushed', 'F2': 'waiting'}, 'the change the page showed is pushed, the later one waits')
            eq(git(repo, 'rev-parse', 'refs/remotes/origin/' + S.default_branch()).strip(),
               f1, 'the remote is at F1, not F2')
        finally:
            if tab:
                tab.close()
            proc.kill()
            proc.wait(timeout=10)
            srv.stop()


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_press_approve)]))
