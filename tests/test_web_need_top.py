"""F870b1: on a Needs you card and in its popup the corner icons (Runner decides, Later) and Close stand on the kind and
age line, never beside the question: at 390px the question is as wide as the card's (and the popup's) inside, with
B803a's and B808's real texts. It saves screenshots of the popup in both themes when F870B1_SHOTS names a folder.

    python3 tests/test_web_need_top.py   (the real page in headless Chromium; skipped without it)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, report

from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402

NEEDS = [
    {'id': 'B808', 'kind': 'B', 'label': 'DECIDE',
     'title': 'The published computer setup command is older than F483 (commit 24a74d779), so a free copy installed from a computer shows Profile Expired and asks the user to tap Finish Setup by hand',
     'ask': 'Publish the new computer setup command, so free installs finish setup by themselves?',
     'what': 'Publish the new computer setup command, so free installs finish setup by themselves?',
     'options': [{'name': 'Publish it', 'rec': True}, {'name': 'Leave the old one up'}],
     'acts': ['need_runner', 'need_later']},
    {'id': 'B803a', 'kind': 'B', 'label': 'CONFIRM',
     'title': 'On the iPhone the first question of the setup sheet sits under the notch and cannot be read until the sheet is scrolled',
     'ask': 'Open the setup sheet on the iPhone and check that the first question shows in full below the notch',
     'what': 'Open the setup sheet on the iPhone and check that the first question shows in full below the notch',
     'acts': ['need_runner', 'need_later']},
]


def snapshot() -> dict:
    ctl = [{'key': 'need_runner', 'label': 'Runner decides'}, {'key': 'need_later', 'label': 'Later'}]
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': NEEDS, 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [], 'controls': ctl, 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async u => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {cards: {}, sheets: {}}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  const inner = el => { const s = getComputedStyle(el), r = el.getBoundingClientRect(); return [r.left + parseFloat(s.paddingLeft), r.right - parseFloat(s.paddingRight)] };
  const SHOT = new URLSearchParams(location.search).get('shot');
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.view = 'needs'; render(true); await wait(200);
    for (const n of FAKE.needs) {
      const card = document.querySelector(`#body [data-k="need:${n.id}"]`);
      if (!card) { out.cards[n.id] = null; continue }
      const [l, r] = inner(card), q = card.querySelector('.asktap .q').getBoundingClientRect(), c = card.querySelector('.needcorner');
      const k = card.querySelector('.askkind').getBoundingClientRect(), cr = c ? c.getBoundingClientRect() : null;
      out.cards[n.id] = {qw: q.width, inner: r - l, corner: !!c, cornerAbove: !!cr && cr.bottom <= q.top + 1, kindTop: k.top};
    }
    for (const n of FAKE.needs) {
      S.sheetArg = n.id; openSheet ? openSheet('need', n.id) : 0; await wait(400);
      const sh = document.querySelector('#sheet');
      const h2 = sh.querySelector('.asktop h2'), close = sh.querySelector('[data-closesheet]'), c = sh.querySelector('.needcorner'), bar = sh.querySelector('.askbar');
      if (!h2 || !close) { out.sheets[n.id] = null; continue }
      const top = sh.querySelector('.asktop').getBoundingClientRect(), q = h2.getBoundingClientRect();
      out.sheets[n.id] = {qw: q.width, inner: top.width, closeAbove: close.getBoundingClientRect().bottom <= q.top + 1,
        cornerAbove: !!c && c.getBoundingClientRect().bottom <= q.top + 1, kindInBar: !!bar && !!bar.querySelector('.asklab'),
        titleBelow: (() => { const t = h2.nextElementSibling; return !!t && t.getBoundingClientRect().top >= q.bottom - 1 })()};
      if (SHOT === n.id) break;
      close.click(); await wait(300);
    }
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); pre.style.display = 'none'; document.body.appendChild(pre);
})();
</script>"""


def build(tmp: Path, theme: str = '') -> Path:
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    head = STUB.replace('<script>', f'<script data-snap="{snap}">', 1)
    if theme:
        head += f'<script>document.documentElement.dataset.theme="{theme}"</script>'
    html = html.replace('<head>', '<head>' + head, 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / f'needtop{theme}.html'
    f.write_text(html, encoding='utf-8')
    return f


def test_need_top(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    f = build(tmp)
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}']
    r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out"[^>]*>(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    print('  390px: ' + json.dumps(o))
    check('error' not in o, 'to its end', o.get('error'))
    for n in NEEDS:
        c, s = o['cards'].get(n['id']), o['sheets'].get(n['id'])
        check(c, f'{n["id"]}: its card is drawn', o)
        check(s, f'{n["id"]}: its popup opens', o)
        if c:
            check(c['corner'], f'{n["id"]}: the card has its corner icons', c)
            check(c['qw'] >= c['inner'] - 2, f'{n["id"]}: the card question is as wide as the card inside', c)
            check(c['cornerAbove'], f'{n["id"]}: the card icons stand above the question', c)
        if s:
            check(s['qw'] >= s['inner'] - 2, f'{n["id"]}: the popup question is as wide as the popup inside', s)
            check(s['closeAbove'] and s['cornerAbove'], f'{n["id"]}: Close and the icons stand above the question', s)
            check(s['kindInBar'], f'{n["id"]}: the kind and age line holds them', s)
            check(s['titleBelow'], f'{n["id"]}: the job sentence follows the question', s)
    shots = os.environ.get('F870B1_SHOTS')
    if shots:
        for theme in ('light', 'dark'):
            g = build(tmp, theme)
            for nid in ('B808', 'B803a'):
                look = ['--force-dark-mode', '--blink-settings=preferredColorScheme=0'] if theme == 'dark' else ['--blink-settings=preferredColorScheme=1']
                subprocess.run([*cmd, *look, '--virtual-time-budget=8000', f'--screenshot={Path(shots) / f"{nid}-{theme}.png"}', g.as_uri() + f'?shot={nid}'],
                               capture_output=True, timeout=120)


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_need_top)]))
