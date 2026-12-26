"""B1241 repro: poll a project's run page snapshot, both by its own web.url and through Runner Home, and print the
run state each one reports, with the time. Usage: python3 poll.py PROJECT_ROOT SECONDS"""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner.home import site_links  # noqa: E402

root, secs = Path(sys.argv[1]), float(sys.argv[2])


def look(url):
    if not url:
        return '-'
    base, _, q = url.partition('?')
    try:
        with urllib.request.urlopen(base.rstrip('/') + '/snapshot?' + q, timeout=3) as r:
            s = json.loads(r.read())
        return f"up={s.get('up')} state={(s.get('run') or {}).get('state')}"
    except Exception as e:  # noqa: BLE001
        return f'ERR {type(e).__name__}: {str(e)[:60]}'


end = time.time() + secs
while time.time() < end:
    try:
        own = (root / '.runner/web.url').read_text().split()[0]
    except Exception:  # noqa: BLE001
        own = ''
    home = (site_links(root) or [''])[-1]
    print(time.strftime('%H:%M:%S'), 'own', own.split('?')[0], look(own), '| home', look(home), flush=True)
    time.sleep(1)
