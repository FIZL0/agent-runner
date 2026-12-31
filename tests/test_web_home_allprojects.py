"""The run page, All projects (F687, option A of K45's page): a bar with Pause all and Stop all (asked, then held with
Undo), one Needs you card per project, projects with the most waiting first, landed as a count.

    python3 tests/test_web_home_allprojects.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from _check import check, eq, report

from agent_runner import home as HM
from agent_runner import web as W
from _web import in_tmp

DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const cut = (a, b) => page.slice(page.indexOf(a), page.indexOf(b, page.indexOf(a)));
const kept = {}, store = {get: k => kept[k], set: (k, v) => { kept[k] = v }}, timers = [], acts = [], clicks = [];
const document = {addEventListener: (n, f) => clicks.push(f)}, setTimeout = (f, ms) => { timers.push(f); return timers.length }, clearTimeout = i => { if (i) timers[i - 1] = () => {} };
const H = {projects: [], tab: '', alerts: []}, S = {snap: {status: ['usage: session 40%, week 12%']}, hob: []}, EX = {}, I = {chev: '>', pin: 'P', clock: 'C'};  // F699: Others' chevron, the pin
const projectOf = k => H.projects.find(p => p.key === k);
let HKEY = 'a', HB = '/', T = '', HOME_PAGE = true;
const esc = s => String(s), render = () => {}, QUESTION_HOLD = 5000, homeErr = () => '', emptyCard = s => s, exampleOffer = () => '';
const card = (h, c, a) => `<div class="card ${c}" ${a}>${h}</div>`, projectLink = (b, k) => '/p/' + k + '/', atAll = () => true;
const homeNeeds = () => H.projects.reduce((n, p) => n + (p.needs || 0), 0), projectCard = p => `[card ${p.key}]`, projectsNow = () => H.projects;
const homeAct = (k, n, a, say) => acts.push([k, n, say]), agoWords = at => Date.now() - at > 3600000 ? '2 h' : 'now';
const usageOf = s => ((s || []).find(l => /^usage: /.test(l)) || '').replace(/^usage: /, '');
eval([cut('const PGROUPS=', 'function projectNow'), cut('function projectAsks', '/* the words under'),
  cut('function landedLine', '\n'), cut('/* --- F687', '/* a project with no run up, on its own')].join('\n').replace(/^const /gm, 'var '));
const press = ds => { const el = {dataset: ds}; for (const f of clicks) f({target: {closest: () => el}, stopImmediatePropagation() {}}) };
H.projects = [
  {key: 'a', name: 'Alpha', state: 'running', running: ['F1', 'F2'], needs: 1, asks: ['F1 - check a thing']},
  {key: 'b', name: 'Beta', state: 'running', running: ['F3'], needs: 2, asks: ['B2 - fix it', 'F4 - look']},
  {key: 'c', name: 'Gamma', state: 'off', needs: 0}];
kept['ar-ask-seen'] = JSON.stringify({'b B2': Date.now() - 7200000});
const out = {};
out.first = projectsHTML();
out.landed = [landedLine({landed: ['x', 'y'], landed_n: 5}), landedLine({})];
press({allact: 'pause'}); out.paused = acts.splice(0);
press({allstop: ''}); out.ask = projectsHTML();
press({allstopgo: 'stop_now'}); out.held = projectsHTML(); out.early = acts.length;
press({allundo: ''}); for (const f of timers) f(); out.undone = [acts.length, projectsHTML().includes('data-allundo')];
press({allstop: ''}); press({allstopgo: 'stop'}); for (const f of timers) f(); out.stopped = acts.splice(0);
H.projects[1].stopping = true; out.stopping = projectsHTML(); press({allundo: ''}); out.taken = acts.splice(0);
H.projects = [H.projects[2]]; out.none = projectsHTML();
// F870c: the shared card: with options (a popup with answers, held with Undo), without, and from an older runner
let sheet = null;
var SHEETS = {}, openSheet = (n, a) => { sheet = n; S.sheetArg = a };
H.projects = [
  {key: 'd', name: 'Delta', state: 'running', needs: 2, asks: ['F9 - Pick a colour', 'F8 - older'], options: {F9: [{name: 'Red', rec: true}, {name: 'Blue'}]},
   items: {F9: {label: 'DECIDE', said: 'Which colour should the very long question about the header use, given everything?'}}},
  {key: 'e', name: 'Echo', state: 'running', needs: 1, asks: ['B5 - Check the phone'], items: {B5: {label: 'CONFIRM', said: 'Check the phone shows the new screen'}}},
  {key: 'o', name: 'Old', state: 'running', needs: 1, asks: ['F7 - Old question']}];
out.shared = projectsHTML();
press({pneedopen: 'd'}); out.sheet = [sheet, SHEETS.pneed ? projectNeedSheet() : ''];
press({papick: '0', pakey: 'd', paid: 'F9'}); out.pheld = [projectsHTML(), projectNeedSheet()];
press({paundo: 'd'}); for (const f of timers) f(); out.pundo = acts.splice(0).length;
S.sheetArg = 'e'; out.sheetE = projectNeedSheet();
console.log(JSON.stringify(out));
"""


def test_all_projects_f687(tmp: Path) -> None:
    if not shutil.which('node'):
        print('  (no node here: the All projects test is skipped)')
        return
    (tmp / 'page.html').write_bytes(W.page_html())
    (tmp / 'd.js').write_text(DRIVER, encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'd.js'), str(tmp / 'page.html')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    check(r.returncode == 0, 'node runs the page script', r.stderr[-1500:])
    if r.returncode:
        return
    o = json.loads(r.stdout)
    f = o['first']
    at = [f.find(x) for x in ('data-k="allbar"', 'Needs you', 'data-k="pneed:b"', 'data-k="pneed:a"', '[card b]', '[card a]', 'Others · 1')]  # F699: Gamma, off with nothing, folds under Others
    check(all(i >= 0 for i in at) and at == sorted(at), 'the bar, then Needs you per project, then the cards; most waiting first', at)
    check('2 runs up · 3 tasks running · usage session 40%, week 12%' in f and 'Pause all' in f and 'Stop all' in f, 'the bar: runs, tasks, usage, Pause all, Stop all', f)
    b = f.split('data-k="pneed:b"')[0].rsplit('<div class="card', 1)[-1] + f.split('data-k="pneed:b"')[1].split('<div class="card')[0]
    check('2 waiting · oldest 2 h' in b and 'Look</div>' in b and 'href="/p/b/#need-F4"' in b and '>Open in Beta<' in b and 'data-psnooze="b"' in b,
          'Beta, from an older runner: count, oldest, the newest question, a plain card with a link', b)
    s = o['shared']
    d = s.split('data-k="pneed:d"')[1].split('<div class="card')[0]
    check('data-pneedopen="d"' in d and 'given everything?' in d and 'Your pick' in d and '1 more in Delta' in d and 'needcorner' in d and 'data-papick' not in d,
          'with options: the whole question taps open its popup; Snooze in the corner; N more', d)
    e = s.split('data-k="pneed:e"')[1].split('<div class="card')[0]
    check('data-pneedopen="e"' in e and 'Check by hand' in e and 'more in' not in e, 'without options: the same card', e)
    old = s.split('data-k="pneed:o"')[1].split('<div class="card')[0]
    check('plain' in old and 'data-pneedopen' not in old and 'href="/p/o/#need-F7"' in old, 'an older runner: a plain card with a link', old)
    check(o['sheet'][0] == 'pneed' and 'data-papick="0"' in o['sheet'][1] and '>Red<' in o['sheet'][1] and 'given everything?' in o['sheet'][1] and '1 more in Delta' in o['sheet'][1],
          'a tap opens the popup with its answers, here', o['sheet'])
    check(all('Answering “Red”' in x and 'data-paundo="d"' in x for x in o['pheld']), 'an answer waits with Undo, on the card and in the popup', o['pheld'])
    eq(o['pundo'], 0, 'Undo sends nothing')
    check('Open in Echo' in o['sheetE'] and 'data-papick' not in o['sheetE'], 'no options: the popup opens it in its project', o['sheetE'])
    eq(f.count('data-k="pneed:'), 2, 'one card per project that waits; none for one with nothing')
    eq(o['landed'], ['<div class="small">5 landed today</div>', ''], 'landed is a count')
    eq([x[:2] for x in o['paused']], [['a', 'pause'], ['b', 'pause']], 'Pause all pauses every run that is up')
    check('Let running tasks finish' in o['ask'] and 'Stop now' in o['ask'] and 'data-allstopgo' in o['ask'], 'Stop all asks how', o['ask'])
    check('data-allundo' in o['held'] and o['early'] == 0, 'a picked stop waits with Undo before it goes', o['held'])
    eq(o['undone'], [0, False], 'Undo sends nothing')
    eq([x[:2] for x in o['stopped']], [['a', 'stop'], ['b', 'stop']], 'let running tasks finish: a gentle stop of each run')
    check('1 run stop once running tasks finish' in o['stopping'] and 'data-allundo' in o['stopping'], 'a gentle stop on its way keeps Undo', o['stopping'])
    eq([x[:2] for x in o['taken']], [['b', 'stop_undo']], 'that Undo takes the stop back')
    check('allbar' not in o['none'], 'no bar with no run up', o['none'])


def test_stop_actions_f687() -> None:
    eq(HM.action_argv('stop_now'), ['stop', '--force'], 'Stop now: stop --force')
    eq(HM.action_argv('stop_undo'), ['stop', '--undo'], 'stop_undo: stop --undo')



SIDE_DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const cut = (a, b) => page.slice(page.indexOf(a), page.indexOf(b, page.indexOf(a)));
const H = {projects: [{key: 'a', name: 'Alpha'}], machine: 'omarchy-desktop', alerts: [], tab: 'devices', opening: '',
  devices: [{id: 'local', host: 'omarchy-desktop'}, {id: 'p1', host: 'laptop'}]}, S = {snap: {}, hob: [], drawer: true};
let HKEY = '', HB = '/', T = '', HOME_PAGE = true, asked = [];
const esc = s => String(s), render = () => {}, I = {projects: '', tools: ''}, PGROUPS = [['run', 'Running']], store = {get() {}, set() {}};
const tabStore = store, history = {replaceState() {}, pushState() {}}, tq = u => u, plainErr = e => String(e), atAll = () => true;
const homeNeeds = () => 0, projectNow = p => p, projectsNow = () => H.projects, OPENING = 'Opening';
const switcherRows = (ps, key, base, t) => ps.map(p => ({key: p.key, name: p.name, group: 'run', said: 'running', needs: 0, href: base + p.key, on: p.key === key}));
const rowsNow = () => switcherRows(projectsNow(), HKEY, HB, T);
const fetch = async u => { asked.push(u); return {json: async () => u.includes('/projects') ? {ok: true, machine: 'laptop', projects: [{key: 'z', name: 'Zeta'}]} : {ok: true, id: 'p1', host: 'laptop'}} };
eval([cut('const devActs=', 'async function devPost'), cut('async function devLoad', 'const GIB='), cut('const meRow=', '/* a project with no run up')].join('\n').replace(/^const /gm, 'var '));
(async () => {
  const out = {};
  devSet('local'); out.local = allSide();
  devSet('p1'); allSide(); for (let i = 0; i < 5; i++) await null; await new Promise(r => setImmediate(r));
  out.peer = allSide(); out.asked = asked;
  devSet(''); out.back = allSide();
  console.log(JSON.stringify(out));
})();
"""


def test_drawer_follows_device_b1052(tmp: Path) -> None:
    if not shutil.which('node'):
        print('  (no node here: the drawer device test is skipped)')
        return
    (tmp / 'page.html').write_bytes(W.page_html())
    (tmp / 'd.js').write_text(SIDE_DRIVER, encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'd.js'), str(tmp / 'page.html')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    check(r.returncode == 0, 'node runs the drawer script', r.stderr[-1500:])
    if r.returncode:
        return
    o = json.loads(r.stdout)
    check('Alpha' in o['local'] and 'omarchy-desktop' in o['local'], 'this machine: its own projects, its name in the footer', o['local'])
    check('Zeta' in o['peer'] and 'Alpha' not in o['peer'], 'another device picked: the drawer lists its projects', o['peer'])
    check('laptop' in o['peer'] and 'omarchy-desktop' not in o['peer'], 'and the footer names that device', o['peer'])
    check('/dev/p1/projects' in o['asked'], "its projects are read through Home's /dev/ID/projects", o['asked'])
    check('Alpha' in o['back'] and 'Zeta' not in o['back'], 'back on Devices: this machine again', o['back'])


def test_ask_items_f870c(tmp: Path) -> None:
    (tmp / 'runner.toml').write_text('', encoding='utf-8')
    subprocess.run(['git', 'init', '-q', str(tmp)], check=True)
    (tmp / 'plan').mkdir()
    (tmp / 'plan' / 'TODO.md').write_text(
        '# Tasks\n\n'
        '- [ ] **F1** look BLOCKED: DECIDE: Which look for the page? [Full (recommended) / Small] https://x.invalid/c1 (asked 2026-12-05 17:08)\n'
        '- [ ] **F2** phone BLOCKED: CONFIRM: Check the phone shows it\n'
        '- [ ] **F3** more work\n', encoding='utf-8')
    eq(HM.ask_items(tmp, ['F1', 'F2', 'F3']),
       {'F1': {'label': 'DECIDE', 'said': 'Which look for the page?'}, 'F2': {'label': 'CONFIRM', 'said': 'Check the phone shows it'}},
       "the whole question and its kind, without the answers' bracket, link and asked-time")


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_all_projects_f687), test_stop_actions_f687, in_tmp(test_drawer_follows_device_b1052), in_tmp(test_ask_items_f870c)]))
