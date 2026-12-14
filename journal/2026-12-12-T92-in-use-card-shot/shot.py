#!/usr/bin/env python3
"""T92: screenshot of a Tools page card whose web page is `in use` (started outside the runner).
Serves the lab (tools/lab.py) with its /tools answered by one runner.toml tool in that state, then takes one shot.
--wait for the card: the first /tools fetch can lose a race with the page's own reload, and the 10 s refresh fills it.

    python3 journal/2026-12-12-T92-in-use-card-shot/shot.py OUT.png WIDTH [--dark]
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import lab  # noqa: E402
from agent_runner import shot, web as W  # noqa: E402

TOOLS = {'secure': True, 'tools': [
    {'name': 'sim', 'label': 'iOS simulator page', 'source': 'runner.toml', 'description': 'The simulator, seen in a browser.',
     'used': True, 'state': 'free', 'words': 'free', 'at': 0, 'page': ':8123', 'run': {'state': 'in use', 'lines': []}},
    {'name': 'docs', 'label': 'Docs preview', 'source': 'runner.toml', 'description': 'For comparison: started by the runner.',
     'used': True, 'state': 'free', 'words': 'free', 'at': 0, 'page': ':8124', 'run': {'state': 'running', 'lines': []}},
    {'name': 'board', 'label': 'Board page', 'source': 'runner.toml', 'description': 'For comparison: stopped.',
     'used': True, 'state': 'free', 'words': 'free', 'at': 0, 'page': ':8125', 'run': {'state': 'stopped', 'lines': []}},
]}

srv, _ = lab.serve(port=0)
inner = W.Handler.do_GET


def do_get(self):
    if urlsplit(self.path).path.endswith('/tools'):
        return self.send(200, json.dumps(TOOLS))
    return inner(self)


W.Handler.do_GET = do_get
url = f'http://127.0.0.1:{srv.server_address[1]}/?t={lab.TOKEN}#tools'
code = shot.cmd_shot([url, '--width', sys.argv[2], '--height', '1700', '--wait', '[data-k^="pagestate:"]', *sys.argv[3:], '--out', sys.argv[1]])
srv.stop()
sys.exit(code)
