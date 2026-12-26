"""B1242: a question answered elsewhere shows open, then minimizes to a chip (the question, shortened, and the pick)
that opens it again when tapped.

    python3 tests/test_web_question_closed.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import web as W  # noqa: E402

STUBS = """
let now = 1000000; Date.now = () => now;
const timers = []; globalThis.setTimeout = (f, ms) => timers.push([now + ms, f]);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const questionKey = (n, id) => n + ' ' + id, QN = {gone: new Set()}, QGONE_KEY = 'g', I = {check: 'V'};
const agoWords = () => '1 min ago', store = {set() {}}; let renders = 0; const render = () => { renders++ };
const S = {thread: 'c1'}, FD = {n: 'c1', live: {closed: [{id: 'u1', question: 'Should the release wait for the long migration to land first?', options: ['Yes', 'No'], pick: 'No', at: 1}]}};
const clicks = []; const document = {addEventListener: (t, f) => clicks.push(f)};
const tap = attrs => clicks.forEach(f => f({target: {closest: sel => { const k = sel.slice(1, -1); return k in attrs ? {dataset: {[k.slice(5)]: attrs[k]}} : null }}}));
const out = [];
"""
STEPS = """
out.push(closedCard('c1'));
now += 5000; timers.forEach(([at, f]) => at <= now && f());
out.push(closedCard('c1'), renders);
tap({'data-qsopen': 'u1'}); out.push(closedCard('c1'));
now += 10000; out.push(closedCard('c1'));
tap({'data-qsmin': 'u1'}); out.push(closedCard('c1'));
console.log(JSON.stringify(out));
"""


def run() -> list | None:
    node = shutil.which('node')
    if not node:
        print('SKIP: no node')
        return None
    js = (W.PAGE_DIR / '090-chats_tail.js').read_text(encoding='utf-8')
    js = js[js.index('/* F758'):]
    r = subprocess.run([node, '-e', STUBS + js + STEPS], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check(False, 'the script runs', r.stderr[-2000:])
        return None
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_minimizes() -> None:
    out = run()
    if out is None:
        return
    first, later, renders, opened, still, again = out
    check('qshut' in first and 'data-qsopen' not in first, 'it shows open at first', first)
    check(later.startswith('<button') and 'data-qsopen="u1"' in later and 'chip' in later, 'later it is a chip', later)
    check('Should the release' in later and '…' in later and 'No' in later and 'Yes' not in later, 'the chip: the question, shortened, and the pick', later)
    check(renders >= 1, 'a redraw is asked for when it minimizes', renders)
    check('qshut' in opened and not opened.startswith('<button'), 'a tap on the chip opens it again', opened)
    check(not still.startswith('<button'), 'opened by hand, it stays open', still)
    eq(again.startswith('<button'), True, 'its head minimizes it again')


if __name__ == '__main__':
    raise SystemExit(report([test_minimizes]))
