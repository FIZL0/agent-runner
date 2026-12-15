#!/usr/bin/env python3
"""F710: the run page's Devices page is now Tools, and it lists the page's links (Tailscale https, the local
network, this machine) and Runner Home's, each with Copy. Shots at 390 and 1280 (skipped with no chromium)."""
from __future__ import annotations

import contextlib
import io
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT))

from _check import FAILED, check  # noqa: E402

from agent_runner import page_links as PL  # noqa: E402

PAGE = ROOT / 'agent_runner' / 'page'
LINKS = ['https://box.tail1.ts.net:8771/?t=k', 'http://192.168.1.5:8770/?t=k', 'http://localhost:8770/?t=k']

print('F710: the nav, title and docs say Tools')
shared = (PAGE / '030-shared.logic.js').read_text(encoding='utf-8')
check("['tools','Tools']" in shared and "['tools','Devices']" not in shared, 'NAV label is Tools')
check("tools:'Tools'" in (PAGE / '150-shared.js').read_text(encoding='utf-8'), 'title bar says Tools')

print('F710: each hosted link shows, labelled')
got = PL.labelled(LINKS + [LINKS[1]])
check([g['url'] for g in got] == LINKS, 'each once, in order', got)
check([g['label'] for g in got] == ['From anywhere (Tailscale, https)', 'On the local network', 'On this machine'],
      'labels', got)
with mock.patch('agent_runner.web_urls.url_file', side_effect=OSError):
    check(PL.links()['links'] == [], 'no web.url: no links, no error')
tools = (PAGE / '130-tools.js').read_text(encoding='utf-8')
part = (PAGE / '131-tools-links.js').read_text(encoding='utf-8')
check('${linksHTML()}' in tools, 'Tools page draws the Links')
check("tq('page-links')" in part and 'Runner Home' in part and 'data-plinkcopy' in part, 'links part: fetch, Home, Copy')
check("'/page-links'" in (ROOT / 'agent_runner' / 'web.py').read_text(encoding='utf-8'), 'the run serves /page-links')


def shots() -> None:
    from agent_runner import shot
    if not shot.browser():
        print('no chromium here: Tools shots skipped')
        return
    from agent_runner import web as W
    out = ROOT / 'build' / 'tools-shots'
    out.mkdir(parents=True, exist_ok=True)
    page = {'ok': True, 'tools': [], 'aliases': [], 'secure': True, 'https': '', 'windows': False, 'stored': '',
            'logins': [], 'terminals': 0}
    with mock.patch.object(PL, 'links', lambda: {'ok': True, 'links': PL.labelled(LINKS),
                                                 'launches': [{'label': 'Released version (installed)', 'cmd': 'agent-runner'},
                                                              {'label': 'Work in progress: task/F771', 'cmd': '/home/me/runs/agent-runner/s1/run'}]}), \
            mock.patch('agent_runner.devices.page', lambda *a, **k: page):
        srv = W.serve('shottok', 0, '127.0.0.1', snap=lambda: {})
        try:
            url = f'http://127.0.0.1:{srv.server_address[1]}/?t=shottok#tools'
            for w in (390, 1280):
                said = io.StringIO()
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                    code = shot.cmd_shot([url, '--width', str(w), '--out', str(out / f'{w}.png')])
                lines = [x for x in said.getvalue().splitlines() if x.startswith(('screenshot:', 'overflow:'))]
                print(f'{w}: ' + ' | '.join(lines))
                check(code == 0 and (out / f'{w}.png').is_file(), f'shot at {w}', said.getvalue()[-400:])
                check(not any(x.startswith('overflow:') and 'none' not in x for x in lines), f'no sideways overflow at {w}', lines)
        finally:
            srv.shutdown()


shots()
raise SystemExit(1 if FAILED else print('\nall checks passed'))
