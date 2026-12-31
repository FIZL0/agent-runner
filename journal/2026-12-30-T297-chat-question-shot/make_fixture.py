"""T297: a page with the run app's real CSS and the markup chatNeedCard (050-home.js) draws for a chat question
with a context paragraph (B1336), the text taken through chat_question.asks_of like a live reply."""
import sys
from html import escape as esc
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agent_runner import chat_question as CQ

text = ('Done with the reader work.\n\nThe disc reader now uses the fast path for every drive, and keeps the old\n'
        'slow path only as a fallback when a sector read fails twice.\n\n'
        'DECIDE: Are you happy with both? [Yes (recommended) / No]')
a = CQ.asks_of(text)[0]
css = ''.join(p.read_text(encoding='utf-8') for p in sorted((ROOT / 'agent_runner/page').glob('*.css')))
opts = ''.join(f'<button type="button" class="btn{" pri" if o.get("rec") else ""}">{esc(o["name"])}</button>' for o in a['options'])
top = (f'<div class="row"><div class="grow"><b class="ell2">{esc(a["question"])}</b>'
       f'<div class="small cnctx">{esc(a["context"])}</div><div class="small">iFizBox chat · 2 min ago</div></div>'
       '<button class="btn">Chat</button><button type="button" class="icon" aria-label="Dismiss question">✕</button></div>')
body = (f'<div class="btns">{opts}</div><form class="row"><input class="fld grow" placeholder="Answer in your words">'
        '<button class="btn">Send</button></form>')
html = f'<!doctype html><meta name="viewport" content="width=device-width"><style>{css}</style><body><main><div class="card need">{top}{body}</div></main>'
Path(sys.argv[1]).write_text(html, encoding='utf-8')
print(a)
