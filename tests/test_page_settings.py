"""F666: Settings' Behaviour section: the rapid / careful / production picker at its top, the keys it sets under it
(each marked when set by hand), and the picker writing [run] mode.

    python3 tests/test_page_settings.py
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

PART = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page' / '124-settings-behaviour.js'

DRIVER = r"""
const fs = require('fs');
const page = fs.readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const set = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const part = fs.readFileSync(process.argv[4], 'utf8');
const logic = page.split('<script id="logic">')[1].split('</script>')[0].replace(/if\(typeof module[^\n]*/, '');
const slice = (a, b) => page.slice(page.indexOf(a), page.indexOf(b));
const S = {f: {}, ob: [], setOpen: {}, set, snap: {}}, esc = t => String(t).replace(/&/g, '&amp;').replace(/"/g, '&quot;'), I = {chev: '', x: ''};
const card = (t, cls = '', attr = '') => `<div ${attr}>${t}</div>`, emptyCard = card, obCards = () => '', controlOf = () => null, foldIn = (k, t) => t, SHEETS = {};
const document = {querySelector: () => null, querySelectorAll: () => []}, render = () => {};
let saved = [], saves = 0;
const draftSet = (id, side, d) => { saved.push([side, id, d.text]); S.draft = {...(S.draft || {}), [`set:${side}:${id}`]: {id, side, text: d.text}} };
const settingsSave = () => { saves++ };
eval(logic + slice('const settingId=', 'function saveSetting(') + part + `
const out = {};
settingsTab('shared'); out.before = settingsHTML();
saveMode('production'); saveMode('nonsense');
out.after = settingsHTML(); out.saved = saved; out.saves = saves;
console.log(JSON.stringify(out));`);
"""


def test_tab(tmp: Path) -> None:
    repo = fake_repo(tmp)
    (repo / 'runner.toml').write_text('[run]\nreview_min_lines = 80\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'settings')
    page = W.PAGE.read_text(encoding='utf-8')
    check('data-setmode' in page and "q('[data-setmode]')" in page, 'the page has the mode picker and its click')
    with mock.patch.dict(os.environ, {'XDG_CONFIG_HOME': str(tmp / 'xdg')}):
        snap = U.settings()
        if shutil.which('node'):
            (tmp / 'set.json').write_text(json.dumps(snap), encoding='utf-8')
            (tmp / 'd.js').write_text(DRIVER, encoding='utf-8')
            r = subprocess.run(['node', str(tmp / 'd.js'), str(W.PAGE), str(tmp / 'set.json'), str(PART)],
                               capture_output=True, text=True, timeout=60)
            check(r.returncode == 0, 'node draws Settings', r.stderr[-1500:])
            if r.returncode == 0:
                o = json.loads(r.stdout)
                b = o['before']
                check('data-k="sett:behaviour"' in b, 'the Behaviour section is drawn')
                eq(re.search(r'data-k="sett:([a-z]+)"', b)[1], 'behaviour', 'Behaviour comes first')
                for m in ('rapid', 'normal', 'careful', 'production'):
                    check(f'data-setmode="{m}"' in b, f'the picker offers {m}')
                check('class="btn pri" data-setmode="normal" aria-pressed="true"' in b, 'F754 normal is picked by default')
                sec = b[b.index('sett:behaviour'):]
                for k in ('run.review_min_lines', 'run.test', 'run.approve'):
                    check(f'data-k="set:{k}"' in sec, f'Behaviour lists {k}')
                eq(b.count('data-k="set:run.review_min_lines"'), 1, 'a Behaviour key is not listed twice')
                row = re.search(r'data-k="set:run\.review_min_lines".*?</button>', b, re.S)[0]
                check('set by hand' in row, 'a key set by hand is marked')
                row = re.search(r'data-k="set:run\.approve".*?</button>', b, re.S)[0]
                check('set by hand' not in row, 'a key left to the mode is not marked')
                eq(o['saved'], [['project', 'run.mode', 'production']], 'the picker drafts [run] mode; a non-mode is refused')
                eq(o['saves'], 1, 'and saves it at once')
                check('class="btn pri" data-setmode="production"' in o['after'], 'the picked mode shows as picked')
        r = U.settings_save([{'table': 'run', 'key': 'mode', 'side': 'project', 'value': 'production'}])
        check(r['ok'], 'the picked mode saves', r)
        eq(tomllib.loads((repo / 'runner.toml').read_text(encoding='utf-8'))['run'].get('mode'), 'production',
           'the picker writes [run] mode')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_tab)]))
