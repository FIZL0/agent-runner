"""T217: render the B1242 answered-elsewhere card and its chip with the page's own script and CSS, for a screenshot.

    python3 journal/2026-12-25-T217-qshut-chip-look/render.py   writes look.html beside it
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tests'))
sys.path.insert(0, str(HERE.parent.parent))
import test_web_question_closed as T  # noqa: E402
from agent_runner import web as W  # noqa: E402

js = (W.PAGE_DIR / '090-chats_tail.js').read_text(encoding='utf-8')
js = js[js.index('/* F758'):]
steps = """
const a = closedCard('c1');
FD.live.closed = [{id: 'u2', question: 'Ship the new chip row to phones now?', options: ['Ship', 'Wait'], at: 1}];
const e = closedCard('c1');
now += 5000;
FD.live.closed = [{id: 'u1', question: 'Should the release wait for the long migration to land first?', options: ['Yes', 'No'], pick: 'No', at: 1}];
console.log(JSON.stringify([a, e, closedCard('c1')]));
"""
r = subprocess.run(['node', '-e', T.STUBS + js + steps], capture_output=True, text=True, timeout=60, check=True)
card, elsewhere, chip = json.loads(r.stdout.strip().splitlines()[-1])
css = ''.join(p.read_text(encoding='utf-8') for p in sorted(W.PAGE_DIR.glob('*.css')))
html = f"""<!doctype html><html><head><meta name=viewport content="width=device-width"><style>{css}</style></head>
<body><main style="padding:12px"><div class="sec">Picked under Needs you, open</div>{card}
<div class="sec">No pick known (Answered elsewhere)</div>{elsewhere}
<div class="sec">Later: the chip</div><div class="chips" style="justify-content:flex-start">{chip}<button class="chip">Other chip</button></div></main></body></html>"""
(HERE / 'look.html').write_text(html, encoding='utf-8')
print('wrote', HERE / 'look.html')
