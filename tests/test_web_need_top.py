"""B1051: a Needs you card opened in place shows its description whole, at the text's colour, and a tap on its top
(title, description, meta line) folds it back, as a decision card does; its buttons and note field do not fold it.

    python3 tests/test_web_need_top.py   (the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402

LONG = 'Choose how the outcome is reported to the person who reads History later, ' * 6


def snapshot() -> dict:
    needs = [{'id': 'F1', 'title': LONG.strip(), 'kind': 'F', 'ask': 'Pick a colour for thing 1', 'what': 'Pick a colour for thing 1',
              'options': [{'name': 'Red'}, {'name': 'Blue'}]}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': needs, 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [], 'controls': U.controls(), 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async u => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  const exp = () => document.querySelector('#body .card.needexp');
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.view = 'needs'; render(true); await wait(200);
    document.querySelector('#body [data-needopen="F1"]').click(); await wait(400);
    let c = exp();
    const d = c.querySelector('.asktop .small'), cs = getComputedStyle(d);
    out.full = d.textContent.trim() === FAKE.needs[0].title && d.scrollHeight <= d.clientHeight + 1 && d.scrollWidth <= d.clientWidth + 1 && cs.textOverflow !== 'ellipsis' && cs.webkitLineClamp === 'none';
    out.colour = cs.color === getComputedStyle(c).color;
    out.colours = [cs.color, getComputedStyle(c).color];
    const fld = c.querySelector('input[data-f]');
    if (fld) { fld.click(); await wait(200) }
    out.fieldStays = !!exp();
    const b = exp().querySelector('.askfoot button:not([data-closesheet])');
    out.btn = b ? b.textContent : '';
    exp().querySelector('.askbody').click(); await wait(200);
    out.bodyStays = !!exp();
    exp().querySelector('.asktop h2').click(); await wait(300);
    out.titleFolds = !exp();
    document.querySelector('#body [data-needopen="F1"]').click(); await wait(400);
    exp().querySelector('.asktop+.small').click(); await wait(300);
    out.metaFolds = !exp();
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_need_top(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'needtop.html'
    f.write_text(html, encoding='utf-8')
    for width, height in ((390, 844), (1280, 900)):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        print(f'  {width}px: {o}')
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        check(o.get('full'), f'the opened card shows its whole description ({width}px)', o)
        check(o.get('colour'), f'the description is at the text colour, not dim ({width}px)', o)
        check(o.get('fieldStays') and o.get('bodyStays'), f'the note field and the body do not fold the card ({width}px)', o)
        check(o.get('titleFolds'), f'a tap on the title folds the card ({width}px)', o)
        check(o.get('metaFolds'), f'a tap on the meta line folds the card ({width}px)', o)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_need_top)]))
