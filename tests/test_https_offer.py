"""F671: setup never needs Tailscale; the page offers it quietly, only while there is no Tailscale https link."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import FAILED, check  # noqa: E402

from agent_runner import https_offer as HO  # noqa: E402
from agent_runner import config as CF  # noqa: E402

print('F671: no Tailscale https link: the page offers it, with how to turn it on')
d = HO.offer(8770, links=lambda p, t: [])
check(d['offer'] is True and 'web_https' in d['how'], 'offer shown with how', d)
print('F671: Tailscale connected with a link: no offer')
d = HO.offer(8770, links=lambda p, t: ['https://box.ts.net:8771/?t=x'])
check(d['offer'] is False, 'no offer', d)
d = HO.offer(8770, links=lambda p, t: 1 / 0)
check(d['offer'] is True, 'a failing lookup: still the offer', d)
print('B1047a: a Tailscale Serve rule 8771->8770 counts as a link, whatever Tailscale says of its connection')
import json  # noqa: E402
import subprocess as sp  # noqa: E402
SERVED = {'TCP': {'8771': {'HTTPS': True}},
          'Web': {'h.ts.net:8771': {'Handlers': {'/': {'Proxy': 'http://127.0.0.1:8770'}}}}}


def fake(serve):
    def run(a, **k):
        out = json.dumps(serve) if a[1] == 'serve' else json.dumps({'BackendState': 'Starting'})
        return sp.CompletedProcess(a, 0, out, '')
    return lambda p, t: HO.served_links(p, t, run=run)


check(HO.offer(8770, links=fake(SERVED))['offer'] is False, 'serve 8771->8770: no offer')
check(HO.offer(8770, links=fake({}))['offer'] is True, 'no serve: the offer')
check(HO.offer(8772, links=fake(SERVED))['offer'] is True, 'a serve for another port: the offer')
print('F671: no tailscale binary at all (the real lookup)')
from unittest import mock  # noqa: E402
import shutil  # noqa: E402
with mock.patch.object(shutil, 'which', lambda t: None):
    check(HO.offer(8770)['offer'] is True, 'offer with no tailscale here')
check(CF.DEFAULTS['run']['web_https'] is False, 'web_https off by default')
root = Path(__file__).resolve().parent.parent / 'agent_runner'
js = (root / 'page' / '099-https-offer.js').read_text(encoding='utf-8')
check('View it from anywhere with Tailscale' in js and "tq('https-offer')" in js, 'the page part reads /https-offer')
check('httpsOfferHTML()' in (root / 'page' / '130-tools.js').read_text(encoding='utf-8'), 'run page Devices shows it')
check('httpsOfferHTML()' in (root / 'page' / '050-home.js').read_text(encoding='utf-8'), 'Home Devices shows it')
check("'/https-offer'" in (root / 'web.py').read_text(encoding='utf-8')
      and "'/https-offer'" in (root / 'home.py').read_text(encoding='utf-8'), 'both servers answer it')
raise SystemExit(1 if FAILED else print('\nall checks passed'))
