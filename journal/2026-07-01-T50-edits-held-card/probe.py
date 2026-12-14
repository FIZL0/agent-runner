"""T50: open a run page in headless chromium and print what its page holds (an eval after it settles)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import shot  # noqa: E402

url, expr = sys.argv[1], sys.argv[2]
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    proc = subprocess.Popen([shot.browser(), *shot.flags(390, 900, False), f'--user-data-dir={os.path.join(tmp, "p")}',
                             '--remote-debugging-port=0', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port = shot.devtools_port(os.path.join(tmp, 'p'), proc)
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
            page = [t for t in json.load(r) if t.get('type') == 'page'][0]
        tab = shot.Tab(page['webSocketDebuggerUrl'])
        tab.call('Page.navigate', url=url)
        for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 4):
            time.sleep(3)
            try:
                print(tab.eval(expr))
            except OSError as e:
                print('eval failed', e)
        tab.close()
    finally:
        proc.kill()
        proc.wait(timeout=10)
