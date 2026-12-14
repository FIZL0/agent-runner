#!/usr/bin/env python3
"""B1144 repro: open a project terminal through the run app's /t/KEY/tool-ID proxy in a real headless chromium,
type a line and read xterm's buffer back. Run from the worktree: python3 journal/.../repro.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
os.environ['AGENT_RUNNER_KEYRING'] = 'off'
from _check import git  # noqa: E402
from agent_runner import devices as D, shot, state as S, tools_terminal as TT, web as W  # noqa: E402

tmp = Path(tempfile.mkdtemp()).resolve()
os.environ['AGENT_RUNNER_DEVICES'] = str(tmp / 'state')
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'homecfg')
repo = tmp / 'proj'
(repo / 'plan').mkdir(parents=True)
git(repo, 'init', '-q', '-b', 'main')
(repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **T1** x | files: a.py\n')
(repo / 'plan/DONE.md').write_text('# DONE\n')
(repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n')
git(repo, 'add', '-A')
git(repo, 'commit', '-qm', 'start')
S.init(repo)
srv = W.serve('tok', 0, '127.0.0.1')
port = srv.server_address[1]
j = D.post(json.dumps({'op': 'term_open', 'where': 'project'}).encode(), S.C)[1]
print('open:', j)
url = f"http://127.0.0.1:{port}/t/tok/{j['frame']}/"
prof = str(tmp / 'prof')
proc = subprocess.Popen([shot.browser(), *shot.flags(1000, 700, False), f'--user-data-dir={prof}',
                         '--remote-debugging-port=0', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    dp = shot.devtools_port(prof, proc)
    with urllib.request.urlopen(f'http://127.0.0.1:{dp}/json/list', timeout=10) as r:
        tab = shot.Tab([t for t in json.load(r) if t.get('type') == 'page'][0]['webSocketDebuggerUrl'])
    tab.call('Page.navigate', url=url)
    text, end, sent = '', time.monotonic() + 30, 0.0
    buf = ("(function(){var t=window.term;if(!t)return '';var b=t.buffer.active,o=[];"
           "for(var i=0;i<b.length;i++){var l=b.getLine(i);if(l)o.push(l.translateToString(true))}return o.join('\\n')})()")
    while time.monotonic() < end:
        try:
            text = tab.eval(buf) or ''
        except OSError:
            text = ''
        if 'xterm-256color 42' in text:
            break
        if text and time.monotonic() > sent:
            tab.eval("window.term && window.term.input('echo $TERM $((6*7))\\r')")
            sent = time.monotonic() + 3
        time.sleep(0.3)
    print('---- buffer ----')
    print(text.strip()[-800:])
    print('RESULT:', 'OK prompt answered' if 'xterm-256color 42' in text else 'FAIL no shell')
    png = tab.call('Page.captureScreenshot', format='png').get('data', '')
    import base64
    (Path(__file__).parent / 'shot.png').write_bytes(base64.b64decode(png))
finally:
    proc.kill()
    TT.op_close_all({}, None)
    srv.stop()
