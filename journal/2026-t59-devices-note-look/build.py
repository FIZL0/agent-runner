"""T59: build pages that show the Devices note (Tailscale https offer) in each state, for `run shot`."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent_runner import web as W  # noqa: E402

OUT = Path(__file__).resolve().parent
SNAP = {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [],
        'releases': [], 'sessions': [], 'queue': [], 'shelved': []}
STATES = {
    'install': {'offer': True, 'state': 'missing', 'action': {'kind': 'install', 'label': 'Install Tailscale', 'link': 'https://tailscale.com/download',
                                                               'text': 'Install Tailscale to open this page from your phone, anywhere.'}},
    'serve': {'offer': True, 'state': 'running', 'action': {'kind': 'serve', 'label': 'Turn on https',
                                                             'text': 'Tailscale is running. Turn on https to open this page from your devices.',
                                                             'cmd': 'tailscale serve --bg --https=8771 http://127.0.0.1:8770'}},
}
for name, offer in STATES.items():
    stub = ("<script>const FAKE=%s,OFFER=%s;window.fetch=async u=>{u=String(u);const j=u.includes('snapshot')?FAKE:u.includes('https-offer')?OFFER:"
            "u.includes('tools')?{tools:[],secure:true}:null;return j?{ok:true,status:200,json:async()=>JSON.parse(JSON.stringify(j))}:new Promise(()=>{})};"
            "window.EventSource=class{addEventListener(){}close(){}};</script>") % (json.dumps(SNAP), json.dumps(offer))
    drv = ("<script>setTimeout(()=>{try{takeSnap(JSON.parse(JSON.stringify(FAKE)));S.view='tools';S.tools={tools:[],secure:true};"
           "render(true);setTimeout(()=>{render(true);const c=document.querySelector('[data-k=httpsoffer]');if(c)c.scrollIntoView()},300)}catch(e){document.body.prepend(String(e))}},300)</script>")
    html = W.page_html().decode()
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + stub, 1).replace('</body>', drv + '</body>', 1)
    (OUT / f'{name}.html').write_text(html, encoding='utf-8')
    print(OUT / f'{name}.html')
