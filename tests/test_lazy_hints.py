#!/usr/bin/env python3
"""B938: in lazyrunner every button a single key presses shows that key in brackets before its label, and the
standard layout shows none (every hint rule is under :root.lazy).

    python3 tests/test_lazy_hints.py        (no network; under a second)
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent_runner.ui_model import RUN_CONTROLS as CONTROLS  # noqa: E402

PAGE = ROOT / 'agent_runner' / 'page'
CSS = re.sub(r'/\*.*?\*/', '', (PAGE / '189-lazy.css').read_text(encoding='utf-8'), flags=re.S)
RUN_JS = (PAGE / '189-lazyrun.js').read_text(encoding='utf-8')
LAZY_JS = (PAGE / '189-lazy.js').read_text(encoding='utf-8')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


rules = re.findall(r"([^{}]*)\{content:'\[([^\]]+)\]'", CSS)
hints = {sel.strip(): key for sel, key in rules}
keys = re.search(r"LAZY_RUN_KEYS=\[([^\]]*)\]", RUN_JS).group(1)
by_tui = {c['tui']: c['key'] for c in CONTROLS if c.get('where') == 'run'}
for k in re.findall(r"'(.)'", keys):
    ctl = by_tui[k]
    sel = [s for s, h in hints.items() if f'[data-ctl="{ctl}"]' in s]
    check(any(hints[s] == k for s in sel), f'B938: the Run card button {ctl} shows [{k}] in lazy mode')
    check(all('.worksecs' in s for s in sel), f'B938: [{k}] shows only on the Work page, where the key works')
check('release_wait' in LAZY_JS and any('release_wait' in s and h == 'R' for s, h in hints.items()),
      'B938: the Release button shows [R]')
check(any('[data-new]' in s and h == 'N' for s, h in hints.items()), 'B938: New chat shows [N] (F841 moved it off c)')
check(any('data-about="new"' in s and h == 'n' for s, h in hints.items()), 'B938: Add a task shows [n]')
for s in hints:
    if '::before' in s and ('data-ctl' in s or 'data-new' in s or 'data-about' in s or 'aria-pressed' in s):
        check(s.startswith(':root.lazy '), f'B938: no hint outside lazy mode ({s[:60]})')

# the page itself: the Work page's Run card, drawn in Chromium, in lazy and in standard layout
DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
takeSnap(Object.assign(JSON.parse(JSON.stringify(FAKE)),{card:['slot_remove','slot_add','pause','go_on','stop']}));
const look=()=>[...document.querySelectorAll('.card:has([data-k="runsaid"]) [data-ctl]')].map(b=>[b.dataset.ctl,getComputedStyle(b,'::before').content]);
for(const l of ['lazy','standard']){uiSet('layout',l);S.thread='';S.view='plan';render(true);await wait(300);out[l]=look()}
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""
chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
if not chrome:
    print('  (no Chromium here: the page check is skipped)')
else:
    sys.path.insert(0, str(ROOT / 'tests'))
    import test_web_question_long as L
    from agent_runner import web as W
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'hints.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1400,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(bool(m), 'B938: Chromium runs the page')
    if m:
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'B938: the page runs to its end {o.get("error")}')
        want = {v: k for k, v in by_tui.items()}
        lazy = [(c, h) for c, h in o.get('lazy', []) if c in want and want[c] in keys]
        check(len(lazy) == 5 and all(h == f'"[{want[c]}]"' for c, h in lazy), f'B938: in lazy mode each Run card button shows its key {lazy}')
        check(bool(o.get('standard')) and all(h in ('none', 'normal') for _, h in o['standard']),
              'B938: in the standard layout no Run card button shows a key')
if fails:
    sys.exit(f'{len(fails)} failed')
