"""F870a (in place of F702): in the Needs you view a tapped card opens the need sheet, as on Home, on every width.

    python3 tests/test_web_needs.py   (the real page in headless Chromium; skipped without it)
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


def snapshot() -> dict:
    needs = [{'id': f'F{i}', 'title': f'Task {i}', 'kind': 'F', 'ask': f'Pick a colour for thing {i}', 'what': f'Pick a colour for thing {i}'} for i in (1, 2)]
    needs[1].update(label='CONCEPT', frame='concept/F2')
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': needs, 'concepts': [], 'log': [], 'release_acts': [], 'releases': [],
            'sessions': [], 'controls': [], 'queue': [], 'shelved': []}


STUB = """<script>
const FAKE = JSON.parse(document.currentScript.dataset.snap);
window.fetch = async u => String(u).includes('snapshot') ? {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(FAKE))} : new Promise(() => {});
window.EventSource = class { addEventListener() {} close() {} };
</script>"""

DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    S.view = 'needs'; render(true); await wait(200);
    const app = $('app');
    out.inline = !app.classList.contains('needinline');
    out.cards = document.querySelectorAll('#body [data-needopen]').length;
    document.querySelector('#body [data-needopen="F1"]').click(); await wait(400);
    const c = $('sheet').classList.contains('open') ? $('sheet') : null;
    out.exp = c && S.sheet === 'need' && S.sheetArg;
    out.close = !!(c && c.querySelector('[data-closesheet]'));
    out.sheet = getComputedStyle($('sheet')).display;
    out.scrim = getComputedStyle($('sheetscrim')).display;
    out.wide = c ? Math.round(c.getBoundingClientRect().width) : 0; out.noexp = !document.querySelector('.needexp');
    out.other = document.querySelectorAll('#body [data-needopen="F2"]').length;
    const fld = c.querySelector('input[data-f]');
    fld.focus(); fld.value = 'blue'; fld.dispatchEvent(new Event('input', {bubbles: true}));
    S.snap.needs[0].age = '2m'; render(true); await wait(100);
    out.kept = document.activeElement === fld && fld.isConnected && fld.value === 'blue';
    c.querySelector('[data-closesheet]').click(); await wait(200);
    document.querySelector('#body [data-needopen="F2"]').click(); await wait(400);
    const c2 = $('sheet').classList.contains('open') ? $('sheet') : null;
    out.frame = !!(c2 && c2.querySelector('iframe[data-keep^="cframe:"]'));
    c2.querySelector('[data-closesheet]').click(); await wait(200);
    out.closed = !$('sheet').classList.contains('open') && document.querySelectorAll('#body [data-needopen]').length === 2;
    S.view = 'home'; render(true); await wait(100);
    needOpen('F1'); await wait(400);
    out.home = getComputedStyle($('sheet')).display !== 'none' && $('sheet').classList.contains('open') && !document.querySelector('#body .card.needexp');
  } catch (e) { out.error = String(e.stack || e) }
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_needs_split(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = W.page_html().decode()
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', html)
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1)
    html = html.replace('</body>', DRIVER + '</body>', 1)
    f = tmp / 'needs.html'
    f.write_text(html, encoding='utf-8')
    for width, height in ((390, 844), (1280, 900)):
        cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={width},{height}', f'--user-data-dir={tmp / f"chrome{width}"}']
        r = subprocess.run([*cmd, '--virtual-time-budget=8000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'Chromium runs the page ({width}px)', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'to its end ({width}px)', o.get('error'))
        check(o.get('inline') and o.get('cards') == 2, f'Needs you shows its cards ({width}px)', o)
        check(o.get('exp') == 'F1' and o.get('close') and o.get('other') == 1 and o.get('noexp'), f'a tapped card opens the need sheet, the cards stay ({width}px)', o)
        check(o.get('sheet') != 'none' and o.get('scrim') != 'none', f'the sheet and its scrim show over Needs you ({width}px)', o)
        check(o.get('wide', 0) > width / 3, f'the sheet is not a sliver ({width}px)', o)
        check(o.get('kept'), f'a field in use in the sheet keeps its words and focus through a redraw ({width}px)', o)
        check(o.get('frame'), f'the opened concept sheet shows its page framed ({width}px)', o)
        check(o.get('closed'), f'Close shuts the sheet ({width}px)', o)
        check(o.get('home'), f'Home still opens the sheet ({width}px)', o)

def test_same_cause_one_card() -> None:
    """F793: two items blocked by one cause (GitHub Actions billing) are one card; the later is folded into it."""
    from agent_runner import outcome_triage as OT
    rows = [{'id': 'T10', 'label': 'BLOCKED', 'title': 'macOS CI check', 'detail': {'notes': []},
             'what': 'BLOCKED: Turn on GitHub Actions billing for lumen; the macOS check cannot run'},
            {'id': 'F5', 'label': 'BLOCKED', 'title': 'Other', 'what': 'BLOCKED: Log in to Cloudflare again; wrangler fails'},
            {'id': 'T37', 'label': 'BLOCKED', 'title': 'GitHub billing',
             'what': 'BLOCKED: Add a card so GitHub Actions billing works again; jobs are refused'}]
    got = OT.fold_same_cause(rows)
    check([r['id'] for r in got] == ['T10', 'F5'], 'one card for the two items with one cause', [r['id'] for r in got])
    check(got[0].get('folded') == [{'id': 'T37', 'title': 'GitHub billing'}], 'the later is folded into the first', got[0])
    check(any('T37' in x for x in got[0]['detail']['notes']), 'the card says what else waits on it', got[0]['detail'])
    check(OT.folded == {'T10': ['T37']}, 'an answer to T10 reopens T37 too', OT.folded)
    check(len(OT.fold_same_cause([{'id': 'A1', 'label': 'DECIDE', 'what': 'DECIDE: Pick the colour of the menu bar'},
                                  {'id': 'A2', 'label': 'DECIDE', 'what': 'DECIDE: Pick the font of the help page'}])) == 2,
          'different questions stay apart')


def test_same_cause_lumen_live() -> None:
    """T125: lumen's real Needs you lines (2026-12-14) plus a second billing ask in another wording: the billing asks
    fold, a task that names the one it waits on folds into it, and the two different Windows VM checks stay apart."""
    from agent_runner import outcome_triage as OT
    lines = [('T46', 'BLOCKED', 'Waits for the T490 test bench to come back online (offline 2 days); nothing built yet'),
             ('T38', 'CONFIRM', "CONFIRM: Play a 1000 Hz tone in Apollo's Windows VM and run lumen's tone check; "
                                'agents may not start the VM.'),
             ('T37', 'BLOCKED', 'BLOCKED: Fix GitHub billing or raise the Actions spending limit; GitHub refuses to '
                                "start lumen's CI jobs. https://github.com/FIZL0/lumen/actions/runs/49245134520"),
             ('T39', 'CONFIRM', "CONFIRM: Run lumen's clipboard check on Apollo in the Windows VM; agents may not "
                                'start that VM.'),
             ('T48', 'BLOCKED', 'BLOCKED: Turn on the ThinkPad T490 and connect Tailscale, so lumen can time video '
                                'decryption on it. ssh omarchy-tp: Connection timed out'),
             ('T52', 'BLOCKED', 'Needs an Apollo Host agents may use; the T490 one (T46) is not built yet'),
             ('T10', 'BLOCKED', "BLOCKED: Fix the GitHub billing so Actions can run lumen's macOS job again.")]
    got = OT.fold_same_cause([{'id': i, 'label': lb, 'what': w, 'title': i} for i, lb, w in lines])
    cards = {r['id']: [f['id'] for f in r.get('folded', [])] for r in got}
    check(cards == {'T46': ['T52'], 'T38': [], 'T37': ['T10'], 'T39': [], 'T48': []},
          "lumen's live asks fold by cause only", cards)


if __name__ == '__main__':
    raise SystemExit(report([test_same_cause_one_card, test_same_cause_lumen_live, in_tmp(test_needs_split)]))
