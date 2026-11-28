"""F527: the run page installable as a Home Screen app: its manifest, icons and service worker from the page server,
and the tags in the page."""
import json
import threading
import urllib.request

from _check import check, eq, report

from agent_runner import web

srv = web.WebServer('tok', 0, '127.0.0.1', snap=lambda: {})
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}/'
try:
    m = json.loads(urllib.request.urlopen(base + 'manifest.webmanifest?t=tok').read())
    eq(m['display'], 'standalone', 'opens full screen')
    check('t=tok' in m['start_url'], 'its start URL keeps the page, signed in')
    check({'192x192', '512x512'} <= {i['sizes'] for i in m['icons']}, 'icons for Android')
    for i in m['icons']:
        got = urllib.request.urlopen(base + i['src'].lstrip('./')).read()
        check(got.startswith(b'\x89PNG'), f'icon {i["sizes"]} served')
    check(urllib.request.urlopen(base + 'icon-180.png?t=tok').read().startswith(b'\x89PNG'), 'the apple-touch-icon')
    sw = urllib.request.urlopen(base + 'sw.js?t=tok')
    check('javascript' in sw.headers['Content-Type'], 'the service worker is JavaScript')
    check("addEventListener('fetch'" in sw.read().decode(), 'it has a fetch handler')
    page = urllib.request.urlopen(base + '?t=tok').read().decode()
    for tag in ('name="apple-mobile-web-app-capable" content="yes"', 'name="mobile-web-app-capable"',
                'apple-touch-icon', 'manifestLink(', "serviceWorker.register(tq('sw.js'))"):
        check(tag in page, f'the page holds {tag}')
finally:
    srv.shutdown()
raise SystemExit(report([]))
