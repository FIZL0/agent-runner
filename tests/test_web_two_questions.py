"""T132: a chat whose answer ends on two questions (chat c254: dead Tailscale forwards; close the lab concept K54) shows
two question cards under Home's Needs you, drawn by the real page in headless Chromium (skipped without it).

    python3 tests/test_web_two_questions.py           (SHOW=1: the picture, in two-questions.png here)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import in_tmp  # noqa: E402
from test_web_question_long import STUB  # noqa: E402

ONE = 'Should agent-runner remove the dead forwards?'
TWO = 'Should agent-runner close the lab concept (K54) as done?'


def need(qid: str, question: str, options: list) -> dict:
    return {'chat': 'c254', 'id': qid, 'title': 'Tidy up', 'question': question, 'at': 1,
            'options': [{'name': n, 'rec': i == 0} for i, n in enumerate(options)]}


def snapshot() -> dict:
    # the two rows chat_question.chat_needs gives for c254's answer (tests/test_chat_question.py, B1129 and B1150)
    return {'up': True, 'project': 'p', 'boot': 'b', 'at': 1, 'status': [], 'needs': [], 'concepts': [], 'log': [], 'release_acts': [],
            'releases': [], 'sessions': [{'name': 'c254', 'title': 'Tidy up', 'state': 'live'}], 'controls': U.controls(), 'queue': [],
            'shelved': [], 'chat_needs': [need('u1', ONE, ['Yes, remove them', 'No, leave them']), need('u1#2', TWO, ['Close it', 'Keep it open'])]}


DRIVER = r"""<script>
(async () => {
  const out = {}, wait = ms => new Promise(r => setTimeout(r, ms || 30));
  try {
    takeSnap(JSON.parse(JSON.stringify(FAKE)));
    goView('home'); await wait(100);
    const cards = [...document.querySelectorAll('[data-k^="chatneed:"]')];
    out.cards = cards.map(c => ({q: c.querySelector('b').textContent, btns: [...c.querySelectorAll('[data-cnpick]')].map(b => b.textContent)}));
    out.side = document.getElementById('app').scrollWidth <= document.getElementById('app').clientWidth;
    // B1151: words typed in the second card stay in that card
    const box = i => document.querySelectorAll('[data-k^="chatneed:"]')[i].querySelector('input');
    box(1).value = 'only the second'; box(1).dispatchEvent(new Event('input', {bubbles: true}));
    render(true); await wait(100);
    out.boxes = [box(0).value, box(1).value];
    box(1).value = ''; box(1).dispatchEvent(new Event('input', {bubbles: true}));
    // B1151: a pick on each card; both wait out their Undo
    document.querySelectorAll('[data-k^="chatneed:"]')[0].querySelector('[data-cnpick]').click(); await wait(50);
    document.querySelectorAll('[data-k^="chatneed:"]')[1].querySelector('[data-cnpick]').click(); await wait(50);
    out.held = [...document.querySelectorAll('[data-k^="chatneed:"]')].map(c => c.dataset.v);
  } catch (e) { out.error = String(e.stack || e) }
  if (SHOT) return;
  const pre = document.createElement('pre'); pre.id = 'out'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
})();
</script>"""


def test_two_cards(tmp: Path) -> None:
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page test is skipped)')
        return
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    shot = bool(os.environ.get('SHOW'))
    html = html.replace('<head>', '<head>' + STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', DRIVER.replace('SHOT', json.dumps(shot)) + '</body>', 1)
    f = tmp / 'two.html'
    f.write_text(html, encoding='utf-8')
    cmd = [chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=390,844', f'--user-data-dir={tmp / "chrome"}', '--virtual-time-budget=10000']
    if shot:
        subprocess.run([*cmd, '--screenshot=' + str(Path.cwd() / 'two-questions.png'), f.as_uri()], timeout=90)
        return
    r = subprocess.run([*cmd, '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'to its end', o.get('error'))
    eq([c['q'] for c in o.get('cards', [])], [ONE, TWO], "two cards under Home's Needs you, in order")
    eq([len(c['btns']) for c in o.get('cards', [])], [2, 2], 'each card has its own two options')
    eq(o.get('boxes'), ['', 'only the second'], "words typed in the second card's box stay out of the first's")
    eq(o.get('held'), ['held', 'held'], 'a pick on each card: both wait out their Undo')
    check(o.get('side'), 'nothing sideways at phone width')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_two_cards)]))
