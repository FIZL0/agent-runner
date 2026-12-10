"""F730: Settings' [models] sizes as two model pickers, Simple and Complex, with Not set dropping the key.

    python3 tests/test_page_settings_sizes.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from _web import fake_repo, in_tmp  # noqa: E402

DRIVER = r"""
const fs = require('fs');
const page = fs.readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const set = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const logic = page.split('<script id="logic">')[1].split('</script>')[0].replace(/if\(typeof module[^\n]*/, '');
const slice = (a, b) => page.slice(page.indexOf(a), page.indexOf(b));
const S = {f: {}, ob: [], setOpen: {}, set, snap: {}}, esc = t => String(t).replace(/&/g, '&amp;').replace(/"/g, '&quot;'), I = {chev: '', x: ''}, SHEETS = {};
const document = {querySelector: () => null, querySelectorAll: () => []}, render = () => {};
let saved = [];
const draftSet = (id, side, d) => { saved.push([side, id, d.text]) };
eval(logic + slice('const settingId=', 'function saveSetting(') + `
const out = {};
const k = settingOf('models.sizes');
out.onRow = onRow(k);
out.field = settingField(k, 'project', true);
saveSizes('simple', 'sonnet', 'project');
out.afterPick = settingField(settingOf('models.sizes'), 'project', true);
saveSizes('simple', '', 'project');
saveSizes('huge', 'opus', 'project');
out.saved = saved;
console.log(JSON.stringify(out));`);
"""


def test_sizes(tmp: Path) -> None:
    repo = fake_repo(tmp)
    with mock.patch.dict(os.environ, {'XDG_CONFIG_HOME': str(tmp / 'xdg')}):
        snap = U.settings()
        if shutil.which('node'):
            (tmp / 'set.json').write_text(json.dumps(snap), encoding='utf-8')
            (tmp / 'd.js').write_text(DRIVER, encoding='utf-8')
            r = subprocess.run(['node', str(tmp / 'd.js'), str(W.PAGE), str(tmp / 'set.json')],
                               capture_output=True, text=True, timeout=60)
            check(r.returncode == 0, 'node draws the sizes field', r.stderr[-1500:])
            if r.returncode == 0:
                o = json.loads(r.stdout)
                check(o['onRow'], 'the sizes pickers stand on the row')
                f = o['field']
                check('textarea' not in f, 'no raw table box')
                eq(f.count('<select'), 2, 'two dropdowns')
                check('data-sizes="simple"' in f and 'data-sizes="complex"' in f, 'Simple and Complex')
                for m in ('opus', 'sonnet', 'haiku', 'Not set'):
                    check(f'>{m}</option>' in f, f'offers {m}')
                check('value="sonnet" selected' in o['afterPick'], 'the picked model shows')
                eq(o['saved'], [['project', 'models.sizes', '{"simple":"sonnet"}'],
                                ['project', 'models.sizes', '{}']], 'picking drafts sizes; Not set drops the key; a bad size is refused')
        else:
            print('check skipped: node is not installed')
        r = U.settings_save([{'table': 'models', 'key': 'sizes', 'side': 'project', 'value': {'simple': 'sonnet'}}])
        check(r['ok'], 'the picked size saves', r)
        eq(tomllib.loads((repo / 'runner.toml').read_text(encoding='utf-8'))['models'].get('sizes'), {'simple': 'sonnet'},
           'it writes sizes = { simple = "sonnet" }')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_sizes)]))
