"""B1047b: the Tailscale note offers one action per state, not prose."""
import json
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import FAILED, check  # noqa: E402

from agent_runner import https_offer_actions as HA  # noqa: E402


def run_with(backend, code=0, err=''):
    def run(a, **k):
        if a[1] == 'status':
            return sp.CompletedProcess(a, 0, json.dumps({'BackendState': backend}), '')
        return sp.CompletedProcess(a, code, '', err)
    return run


have = lambda n: '/usr/bin/' + n  # noqa: E731
none = lambda p, t: []  # noqa: E731

print('B1047b: not installed: an Install button for this OS, link and command')
d = HA.offer_actions(8770, which=lambda n: None, os_name='Linux')
a = d['action']
check(d['offer'] and d['state'] == 'missing' and a['kind'] == 'install', 'install', d)
check(a['link'] == 'https://tailscale.com/download/linux' and 'install.sh' in a['cmd'], 'link and command', a)
check('brew' in HA.action_for('missing', 8770, 'Darwin')['cmd'], 'mac command')
print('B1047b: installed, logged in, no Serve link: Turn on https')
d = HA.offer_actions(8770, which=have, run=run_with('Running'), links=none)
check(d['state'] == 'unserved' and d['action']['kind'] == 'serve' and d['action']['label'] == 'Turn on https', 'serve', d)
check('8770' in d['action']['cmd'], 'port in command', d)
print('B1047b: installed, not logged in: Log in')
d = HA.offer_actions(8770, which=have, run=run_with('NeedsLogin'), links=none)
check(d['state'] == 'logged-out' and d['action']['kind'] == 'login', 'login', d)
print('B1047b: served: no note')
d = HA.offer_actions(8770, which=have, run=run_with('Running'), links=lambda p, t: ['https://h:8771/'])
check(d['offer'] is False and d['action'] is None, 'no action', d)
print('B1047b: Turn on https runs tailscale serve; failure gives the command to copy')
seen = []
ok = HA.turn_on(8770, run=lambda a, **k: seen.append(a) or sp.CompletedProcess(a, 0, '', ''))
check(ok == {'ok': True} and seen == [['tailscale', 'serve', '--bg', '8770']], 'ran', (ok, seen))
bad = HA.turn_on(8770, run=run_with('Running', 1, 'Access denied'))
check(not bad['ok'] and 'Access denied' in bad['error'] and bad['cmd'].startswith('sudo '), 'error', bad)
print('B1047b: the page part draws the action, not the prose')
js = (Path(__file__).resolve().parent.parent / 'agent_runner/page/099-https-offer.js').read_text()
check('data-hoon' in js and 'data-hocopy' in js and 'HTSO.d.how' not in js, 'buttons in page part')
sys.exit(1 if FAILED else 0)
