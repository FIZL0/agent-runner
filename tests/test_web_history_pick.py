"""The run page, B1057: a mouse selects words in one way at the live end and scrolled back. At the end the session's
frame hands a drag to the page, which selects in the history, as it does scrolled back; a click, a double click and
Ctrl+C behave as they do there.

    python3 tests/test_web_history_pick.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report
from _web import in_tmp

from agent_runner import web as W

PART = Path(W.__file__).parent / 'page' / '093-history-pick.js'
NODE = bool(shutil.which('node'))

FRAME = r"""
const at = {}, sent = [], out = {}, calls = [];
let picked = '', clip = '', mode = 'none', may = true, takes = true, pageWords = '';
globalThis.addEventListener = (t, f) => (at[t] = at[t] || []).push(f);
globalThis.removeEventListener = (t, f) => { at[t] = at[t].filter(x => x !== f) };
globalThis.HTMLElement = class { focus() {} };
globalThis.location = {origin: 'o'}; globalThis.window = globalThis;
globalThis.parent = {postMessage() {}, feedPickMay: () => may, feedPickDrop: () => calls.push('drop'),
  feedPick: (x0, y0, x, y) => { calls.push(['pick', x0, x]); if (takes) pageWords = 'page words'; return takes },
  feedPickWord: (x, y, n) => { calls.push(['word', n]); return takes }, feedPicked: () => pageWords};
globalThis.matchMedia = () => ({matches: false}); globalThis.WebSocket = class {};
Object.defineProperty(globalThis, 'navigator', {value: {platform: 'Linux x86_64'}});
globalThis.MouseEvent = class { constructor(type, o) { Object.assign(this, o, {type}) } };
globalThis.document = {fonts: {load: () => ({then() {}})}, execCommand() { fire('copy', {clipboardData: {setData: (k, v) => { clip = v }}}) }};
const box = {dispatchEvent(e) { sent.push(e.type + (e.detail > 1 ? e.detail : '')) }};
globalThis.term = {element: {contains: () => true, querySelector: () => box}, get modes() { return {mouseTrackingMode: mode} }, focus() {}, textarea: {select() {}},
  hasSelection: () => !!picked, getSelection: () => picked, clearSelection() { picked = '' }};
function fire(type, o) { const e = Object.assign({type, isTrusted: true, target: box, button: 0, buttons: 0, clientX: 0, clientY: 0, detail: 1, stopped: false,
  preventDefault() {}, stopImmediatePropagation() { this.stopped = true }}, o); for (const f of [...at[type] || []]) { f(e); if (e.stopped) break } return e }
HEADJS
const take = () => [sent.splice(0), calls.splice(0)];
const press = (o, x) => { fire('mousedown', {buttons: 1, ...o}); if (x) for (const s of [x / 2, x]) fire('mousemove', {buttons: 1, clientX: s}); fire('mouseup', {clientX: x || 0, ...o}); return take() };
fire('pointerdown', {pointerType: 'mouse'});
for (const m of ['none', 'drag']) {
  mode = m; const o = out[m] = {};
  o.drag = press({}, 30);
  o.copy = [fire('keydown', {keyCode: 67, key: 'c', ctrlKey: true}).stopped, clip]; clip = '';
  o.click = press({}); pageWords = '';
  o.word = press({detail: 2});
  o.interrupt = fire('keydown', {keyCode: 67, key: 'c', ctrlKey: true}).stopped;
  takes = false; o.fallback = press({}, 30); takes = true;
  may = false; o.menu = press({}, 30); may = true;
}
console.log(JSON.stringify(out));
"""

PAGE = r"""
const out = {};
let sel = null, armed = 0, may = true;
const rows = {contains: n => !!n && n.row, id: 'rows'};
const past = {style: {pointerEvents: 'none'}};
const $ = k => k === 'feedpast' ? past : rows;
const HX = {n: 'c1', st: ''}, FD = {n: 'c1', frame: {getBoundingClientRect: () => ({left: 100, top: 50})}};
const pastMay = () => may, pastArm = () => { armed++; HX.st = 'armed'; return true }, pastPicked = () => !!sel && sel.a !== sel.b;
let rested = 0; const pastRestSoon = () => rested++;
const seen = [];
const document = {caretPositionFromPoint: (x, y) => { seen.push([x, y, past.style.pointerEvents]); return y < 0 ? null : {offsetNode: {row: true, x}, offset: x % 7} }};
const getSelection = () => ({setBaseAndExtent(a, ao, b, bo) { sel = {a: a.x + ':' + ao, b: b.x + ':' + bo} }, removeAllRanges() { sel = null },
  toString: () => sel ? sel.a + '-' + sel.b : ''});
CODE
out.pick = [feedPick(10, 5, 40, 5), armed, HX.st, sel, seen.slice(0), past.style.pointerEvents];
out.picked = feedPicked();
feedPick(10, 5, 60, 5); out.more = [armed, sel];
feedPickDrop(); out.drop = [sel, feedPicked()];
may = false; HX.st = ''; out.menu = [feedPickMay(), feedPick(10, 5, 40, 5), armed]; may = true;
out.none = [feedPick(10, -200, 40, 5), rested];
console.log(JSON.stringify(out));
"""


def test_frame(tmp: Path) -> None:
    """At the live end the frame hands a plain drag to the page; a click still reaches the session, Ctrl+C copies the
    page's words and is no interrupt, and where the page cannot take it the terminal selects as before."""
    if not NODE:
        print('  (no node here: skipped)')
        return
    head = W.session_frame.with_head(b'<head>', 'c6', 'dark').decode().split('<script>', 1)[1].split('</script>', 1)[0]
    (tmp / 'f.js').write_text(FRAME.replace('HEADJS', head), encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'f.js')], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and r.stdout, "node runs the frame's script", r.stderr[-1500:])
    if not r.stdout:
        return
    out = json.loads(r.stdout)
    for m in ('none', 'drag'):
        o = out[m]
        eq(o['drag'], [[], ['drop', ['pick', 0, 15], ['pick', 0, 30]]], f'{m}: a drag selects in the page, the terminal is sent nothing')
        eq(o['copy'], [True, 'page words'], f'{m}: Ctrl+C copies the words selected in the page')
        eq(o['click'], [['mousedown', 'mouseup'], ['drop']], f'{m}: a click lets go of them and is the session\'s')
        eq(o['word'], [[], ['drop', ['word', 2]]], f'{m}: a double click selects a word in the page')
        eq(o['interrupt'], False, f'{m}: with nothing selected Ctrl+C is the session\'s')
        eq(o['fallback'][1], ['drop', ['pick', 0, 15]], f'{m}: where the page finds no words the terminal takes the drag')
        check(o['fallback'][0][:1] == ['mousedown'], f'{m}: the press is given to the terminal', o['fallback'])
        eq(o['menu'][1], ['drop'], f'{m}: over a menu the page is not asked')


def test_page(tmp: Path) -> None:
    """The page's side: the frame's points are the history's, drawn over the session for the pick."""
    if not NODE:
        print('  (no node here: skipped)')
        return
    (tmp / 'p.js').write_text(PAGE.replace('CODE', PART.read_text(encoding='utf-8')), encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'p.js')], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and r.stdout, 'node runs the pick', r.stderr[-1500:])
    if not r.stdout:
        return
    o = json.loads(r.stdout)
    eq(o['pick'], [True, 1, 'armed', {'a': '110:5', 'b': '140:0'}, [[110, 55, 'auto'], [140, 55, 'auto']], 'none'],
       'the history is drawn and the words between the two points are selected in it')
    eq(o['picked'], '110:5-140:0', 'their words, for a copy')
    eq(o['more'], [1, {'a': '110:5', 'b': '160:6'}], 'the drag goes on, armed once')
    eq(o['drop'], [None, ''], 'a press lets go of them')
    eq(o['menu'], [False, False, 1], 'over a menu the terminal keeps it')
    eq(o['none'], [False, 1], 'no words under the press: the terminal keeps it')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(t) for t in (test_frame, test_page)]))
