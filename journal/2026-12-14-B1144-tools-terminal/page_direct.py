#!/usr/bin/env python3
"""B1144: the whole path as the person took it: the run page through Runner Home (argv: https base, Home token,
project key) in a headless chromium, Tools > terminal > Project clicked, then the frame's xterm read for a shell.
--width 390 for a phone's width. The terminal is ended at the end."""
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import shot  # noqa: E402

url = sys.argv[1] + '#tools'  # B1144 (2026-12-15): the run page's own URL (web.url), no Home in between
width = int(sys.argv[sys.argv.index('--width') + 1]) if '--width' in sys.argv else 1280
prof = tempfile.mkdtemp() + '/prof'
proc = subprocess.Popen([shot.browser(), *shot.flags(width, 850, False), f'--user-data-dir={prof}',
                         '--remote-debugging-port=0', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
BUF = ("(function(){var f=document.querySelector('iframe.termframe');var t=f&&f.contentWindow&&f.contentWindow.term;"
       "if(!t)return '';var b=t.buffer.active,o=[];for(var i=0;i<b.length;i++){var l=b.getLine(i);"
       "if(l)o.push(l.translateToString(true))}return o.join('\\n')})()")
OVERLAY = ("(function(){var f=document.querySelector('iframe.termframe');var d=f&&f.contentDocument;"
           "return d?d.body.innerText.slice(-300):'no frame'})()")
tab = None
try:
    dp = shot.devtools_port(prof, proc)
    with urllib.request.urlopen(f'http://127.0.0.1:{dp}/json/list', timeout=10) as r:
        tab = shot.Tab([t for t in json.load(r) if t.get('type') == 'page'][0]['webSocketDebuggerUrl'])
    tab.call('Page.navigate', url=url)
    if not shot.wait_for(tab, '[data-tool="termopen"][data-where="project"]', 'present', 40):
        print('no Project terminal button:', tab.eval('document.body.innerText.slice(0,500)'))
        sys.exit(2)
    tab.eval('document.querySelector(\'[data-tool="termopen"][data-where="project"]\').click()')
    text, end, sent = '', time.monotonic() + 40, 0.0
    while time.monotonic() < end:
        try:
            text = tab.eval(BUF) or ''
        except OSError:
            text = ''
        if 'xterm-256color 42' in text:
            break
        if text.strip() and time.monotonic() > sent:
            tab.eval("(function(){var t=document.querySelector('iframe.termframe').contentWindow.term;"
                     "t.input('echo $TERM $((6*7))\\r')})()")
            sent = time.monotonic() + 3
        time.sleep(0.3)
    print('said:', tab.eval("(document.getElementById('termsaid')||{}).textContent"))
    print('---- buffer ----')
    print(text.strip()[-800:])
    print('---- frame text ----')
    print(tab.eval(OVERLAY))
    print('RESULT:', 'OK prompt answered' if 'xterm-256color 42' in text else 'FAIL no shell')
    png = tab.call('Page.captureScreenshot', format='png').get('data', '')
    (Path(__file__).parent / f'page_{width}.png').write_bytes(base64.b64decode(png))
finally:
    if tab:
        try:
            tab.eval("termClick({dataset:{tool:'termhide'}})")
            time.sleep(1)
        except OSError:
            pass
    proc.kill()
