#!/usr/bin/env python3
"""B1144: open a Tools terminal through Runner Home (argv: https base, Home token, project key), load its frame in a
headless chromium, type a line, read xterm's buffer, then end the terminal."""
import base64
import http.client
import json
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import shot  # noqa: E402

u = urlsplit(sys.argv[1])
key, proj = sys.argv[2], sys.argv[3]
host, port = u.hostname, u.port
origin = f'https://{host}:{port}'


def post(body):
    c = http.client.HTTPSConnection(host, port, timeout=30, context=ssl.create_default_context())
    c.request('POST', f'/p/{proj}/tools?t={key}', body=json.dumps(body).encode(),
              headers={'Origin': origin, 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'})
    return json.loads(c.getresponse().read())


j = post({'op': 'term_open', 'where': 'project'})
print('open:', j)
url = f"{origin}/p/{proj}/t/{key}/{j['frame']}/"
tmp = tempfile.mkdtemp()
prof = tmp + '/prof'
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
    (Path(__file__).parent / 'home_shot.png').write_bytes(base64.b64decode(png))
finally:
    proc.kill()
    print('close:', post({'op': 'term_close', 'id': j['id']}))
