"""F462, F591: Settings' two tabs, This machine (the machine file) and This project with its Save scope, Shared
(runner.toml) or Local (runner.local.toml); the marker of the value that wins (Local > This machine > Shared), and each
tab and scope saving to its own file.

    python3 tests/test_settings_tabs.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, git, report  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import fake_repo, in_tmp  # noqa: E402

DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const set = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const logic = page.split('<script id="logic">')[1].split('</script>')[0].replace(/if\(typeof module[^\n]*/, '');
const slice = (a, b) => page.slice(page.indexOf(a), page.indexOf(b));
const S = {f: {}, ob: [], setOpen: {}, set, snap: {}}, esc = t => String(t).replace(/&/g, '&amp;').replace(/"/g, '&quot;'), I = {chev: '', x: ''};
const card = t => `<div>${t}</div>`, emptyCard = card, obCards = () => '', controlOf = () => null, foldIn = (k, t) => t, SHEETS = {};
const document = {querySelector: () => null, querySelectorAll: () => []}, render = () => {};
let saved = [];
const draftSet = (id, side, d) => saved.push([side, id, d.text]);
eval(logic + slice('const settingId=', 'function saveSetting(') + slice('/* the stepper:', 'NOPE').split('\n}\n')[0] + '\n}\n' + `
const out = {};
const draw = (tab, changed) => { settingsTab(tab); S.setChanged = changed; return settingsHTML() };
out.shared = draw('shared', false); out.local = draw('local', false); out.machine = draw('machine', false);
out.sc = draw('shared', true); out.lc = draw('local', true); out.mc = draw('machine', true);
for (const t of ['shared', 'local', 'machine']) { settingsTab(t); stepSetting('run.slots', 1) }
out.saved = saved;
settingsTab('device'); out.marker = [S.setTab, setTab()];
out.sides = [draftSides({a: {side: 'project'}, b: {side: 'device'}, c: {side: 'machine'}}), draftSides({a: {side: 'device'}})];
console.log(JSON.stringify(out));`);
"""


def _repo(tmp: Path) -> Path:
    repo = fake_repo(tmp)
    (repo / 'runner.toml').write_text('[run]\nslots = 4\nweekly_max = 70\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\nrunner.local.toml\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'settings')
    (repo / 'runner.local.toml').write_text('[run]\nslots = 6\n', encoding='utf-8')
    return repo


def test_tabs(tmp: Path) -> None:
    repo = _repo(tmp)
    page = W.PAGE.read_text(encoding='utf-8')
    for part in ('data-settab', '.settabs', '.setover', "q('[data-settab]')"):
        check(part in page, f'the page has {part}')
    check('devsetsave' not in page, 'the raw name=value form of the machine file is gone')
    if not shutil.which('node'):
        return
    with mock.patch.dict(os.environ, {'XDG_CONFIG_HOME': str(tmp / 'xdg')}):
        (tmp / 'xdg' / 'agent-runner').mkdir(parents=True)
        (tmp / 'xdg' / 'agent-runner' / 'runner.toml').write_text('[run]\nslots = 5\n', encoding='utf-8')
        snap = U.settings()
    row = next(k for t in snap['tables'] if t['table'] == 'run' for k in t['keys'] if k['key'] == 'slots')
    eq((row['value'], row['source'], row['machine']), (6, 'device', 5), 'Local wins over This machine')
    (tmp / 'set.json').write_text(json.dumps(snap), encoding='utf-8')
    (tmp / 'tabs.js').write_text(DRIVER, encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'tabs.js'), str(W.PAGE), str(tmp / 'set.json')], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, 'node draws Settings', r.stderr[-1500:])
    if r.returncode:
        return
    o = json.loads(r.stdout)
    slots = lambda h: re.search(r'data-k="set:run\.slots".*?<b>(\d+)</b>', h, re.S)[1]  # noqa: E731
    check('This machine · 1' in o['shared'] and 'aria-pressed="true">This project' in o['shared'], 'This project is in view; This machine counts its own')
    check('aria-pressed="true">Shared' in o['shared'] and 'aria-pressed="true">Local' in o['local'], 'the Save scope switch')
    check('aria-label="Save scope"' not in o['machine'] and 'setsplit' not in o['machine'], 'This machine is a plain pill, no Save scope switch')
    for x in ('shared', 'local'):  # F603: one row, the scope toggle inside This project's pill
        eq(o[x].count('class="row settabs'), 1, f'{x}: no second scope row')
        pill = re.search(r'<span class="btn pri setsplit">.*?</span></span>', o[x], re.S)
        check(pill and 'This project' in pill[0] and 'data-settab="local"' in pill[0] and 'class="setdiv"' in pill[0], f'{x}: This project is a split pill with Shared/Local')
    check('class="setsc on" data-settab="local"' in o['local'] and 'class="setsc on" data-settab="shared"' in o['shared'], 'the active scope is highlighted in the pill')
    check('committed for everyone' in o['shared'] and 'not committed' in o['local'] and 'every project on this machine' in o['machine'],
          'a line says where each saves')
    eq([slots(o[x]) for x in ('shared', 'local', 'machine')], ['4', '6', '5'], 'each shows its own file’s value')
    check('Local wins: 6' in o['shared'] and 'data-settab="device" data-id="run.slots"' in o['shared'], 'Shared marks that Local wins')
    check('Local wins: 6' in o['machine'], 'This machine marks that Local wins')
    check('wins:' not in re.search(r'data-k="set:run\.slots".*?</div>\s*</div>', o['local'], re.S)[0] and 'data-setreset="device" data-id="run.slots"' in o['local'],
          'Local, which wins, has Reset and no marker')
    check('data-setopen="#file"' in o['shared'] and 'data-setopen="#file"' not in o['local'] and 'data-setopen="#file"' not in o['machine'],
          'Project file is under Shared only')
    eq(re.search(r'Changed (\d+)', o['sc'])[1], '2', 'Changed on Shared: what runner.toml sets')
    eq((re.search(r'Changed (\d+)', o['lc'])[1], re.search(r'Changed (\d+)', o['mc'])[1]), ('1', '1'), 'Changed on Local and This machine: their own values')
    check('set:run.weekly_max' in o['sc'] and 'set:run.weekly_max' not in o['lc'], 'each lists its own file’s')
    eq(o['saved'], [['project', 'run.slots', '5'], ['device', 'run.slots', '7'], ['machine', 'run.slots', '6']], 'a row edits the file in view')
    eq(o['marker'], ['project', 'device'], "a marker's tap shows This project, Local")
    eq(o['sides'], ['1 this machine, 1 shared, 1 local', ''], 'the bar names the files only when more than one has changes')


def test_saves(tmp: Path) -> None:
    repo = _repo(tmp)
    mf = tmp / 'xdg' / 'agent-runner' / 'runner.toml'
    put = lambda side, v: {'table': 'run', 'key': 'weekly_max', 'side': side, 'value': v}  # noqa: E731
    with mock.patch.dict(os.environ, {'XDG_CONFIG_HOME': str(tmp / 'xdg')}):
        r = U.settings_save([put('machine', 80)])
        check(r['ok'], 'This machine saves', r)
        got = lambda f: tomllib.loads(f.read_text(encoding='utf-8'))['run']  # noqa: E731
        eq(got(mf), {'weekly_max': 80}, 'This machine saves to the machine file')
        eq(r['was'], [{'table': 'run', 'key': 'weekly_max', 'side': 'machine', 'was': {'has': False, 'value': None},
                       'now': {'has': True, 'value': 80}}], 'with what Undo needs')
        row = lambda: next(k for t in U.settings()['tables'] if t['table'] == 'run' for k in t['keys'] if k['key'] == 'weekly_max')  # noqa: E731
        eq((row()['value'], row()['source']), (80, 'machine'), 'This machine wins over Shared')
        check(U.settings_save([put('device', 90)])['ok'], 'Local saves')
        eq(got(repo / 'runner.local.toml').get('weekly_max'), 90, 'Local saves to runner.local.toml')
        eq((row()['value'], row()['source']), (90, 'device'), 'Local wins over This machine')
        check(U.settings_save([put('project', 75)])['ok'], 'Shared saves')
        eq(got(repo / 'runner.toml').get('weekly_max'), 75, 'Shared saves to runner.toml')
        check(U.settings_save([{**put('machine', None), 'unset': True}])['ok'], 'This machine resets')
        check('weekly_max' not in mf.read_text(encoding='utf-8'), 'the reset takes it out of the machine file')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_tabs), in_tmp(test_saves)]))
