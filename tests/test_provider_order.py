"""F891: [models] order and move_on: saved, fill the fallback chain on the same tier, skip a provider with no
login; a fake limit moves a new task to the next logged-in provider and back after the reset."""
from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import check, eq, git, report

from agent_runner import fallback as FB, provider_order as PO, state  # noqa: E402
from agent_runner.config import Config, settled  # noqa: E402

LOGGED = {'claude': True, 'copilot': False, 'codex': True, 'gemini': True}


def fake_login(p, providers):
    return LOGGED.get(p, False)


def test():
    repo = Path(tempfile.mkdtemp(prefix='agent-runner-order-'))
    git(repo, 'init', '-q')

    def load(text):
        (repo / 'runner.toml').write_text(text, encoding='utf-8')
        return Config(repo)

    with mock.patch.object(PO, 'has_login', fake_login):
        c = load('[models]\norder = ["claude", "copilot", "codex"]\nmove_on = true\n')
        eq((c.order, c.move_on), (['claude', 'copilot', 'codex'], True), 'order and switch saved and read')
        s = settled(c)
        eq((s['models', 'order'], s['models', 'move_on']), (['claude', 'copilot', 'codex'], True), 'settled has both')
        eq(c.fallback[0], 'opus', 'chain starts with claude on the code tier')
        check(not any(m.startswith('copilot:') for m in c.fallback), 'copilot (no login) skipped', c.fallback)
        check(any(m.startswith('codex:') for m in c.fallback), 'codex on the same tier', c.fallback)
        eq(load('[models]\norder = ["claude", "codex"]\n').fallback, [], 'switch off: no chain, tasks wait')
        eq(load('[models]\norder = ["claude", "codex"]\nmove_on = true\nfallback = ["sonnet"]\n').fallback,
           ['sonnet'], 'an explicit fallback wins over the order')
        eq(load('[models]\norder = ["claude", "codex"]\nfallback = ["sonnet"]\n').fallback, [],
           'switch off with an order: tasks wait, even with a fallback set')
        eq(load('[models]\nfallback = ["sonnet"]\n').fallback, ['sonnet'], 'no order: fallback works as before')
        eq(PO.tier_of('codex:gpt-6.1-terra'), 'sonnet', 'tier read through TIERS')
        for bad in ('order = "claude"', 'order = ["claude", "claude"]', 'move_on = "yes"'):
            try:
                load(f'[models]\n{bad}\n')
                check(False, f'refused: {bad}')
            except SystemExit:
                check(True, f'refused: {bad}')
    eq(PO.chain(['claude', 'copilot', 'codex'], 'sonnet', lambda v, w: v, lambda p: p != 'copilot'),
       ['sonnet', 'codex:sonnet'], 'chain keeps tier, skips no login')

    # a fake limit on the chain the order made: claude capped -> a new task starts on codex (copilot, no login,
    # skipped); after the reset back on claude
    notes = Path(tempfile.mkdtemp(prefix='agent-runner-order-notes-'))
    state.C = SimpleNamespace(notes=lambda n: notes / n, fallback=c.fallback, providers={}, command='run')
    codex = next(m for m in c.fallback if m.startswith('codex:'))
    with mock.patch('agent_runner.fallback.login_names', lambda p: ['']), \
            mock.patch('agent_runner.fallback.harness_model', lambda m, p: ':' in m), \
            mock.patch('agent_runner.fallback.usage_held_logins', lambda: frozenset()), \
            mock.patch('agent_runner.login.missing', lambda m, c: ''), \
            mock.patch('agent_runner.claude_use.lacking', lambda m, c: False), \
            mock.patch('agent_runner.fallback.multi', lambda: False, create=True):
        eq(FB.start_model('opus'), 'opus', 'no limit: the first provider')
        (notes / 'capped.json').write_text(json.dumps({'claude': time.time() + 60}))
        eq(FB.start_model('opus'), codex, 'at a limit: the next logged-in provider')
        (notes / 'capped.json').write_text(json.dumps({'claude': time.time() - 1}))
        eq(FB.start_model('opus'), 'opus', 'after the reset: back to the first')


DRIVER = r"""
const page = require('fs').readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const set = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const logic = page.split('<script id="logic">')[1].split('</script>')[0].replace(/if\(typeof module[^\n]*/, '');
const slice = (a, b) => page.slice(page.indexOf(a), page.indexOf(b));
const S = {f: {}, ob: [], setOpen: {}, set, snap: {}, setTab: 'project', logins: null}, esc = t => String(t).replace(/&/g, '&amp;').replace(/"/g, '&quot;');
const I = {chev: '', x: ''}, card = t => `<div>${t}</div>`, emptyCard = card, obCards = () => '', controlOf = () => null, foldIn = (k, t) => t, SHEETS = {};
const document = {querySelector: () => null, querySelectorAll: () => [], addEventListener: () => {}}, render = () => {};
let saved = [];
const draftSet = (id, side, d) => saved.push([side, id, d.text]), draftDrop = () => {};
eval(logic + slice('function orderList(', "document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-ordermove]')") + slice('const settingId=', '/* the stepper:') + `
const out = {row: settingRow(settingOf('models.order'), {}), sw: settingRow(settingOf('models.move_on'), {})};
orderMove('claude', 1, 'project'); out.moved = saved;
console.log(JSON.stringify(out));`);
"""


def test_page():
    """The Settings row draws the list, greys a provider with no login, and a move is a draft change."""
    import os
    import shutil
    import subprocess
    if not shutil.which('node'):
        print('  skip: no node')
        return
    from _web import fake_repo
    from agent_runner import web as W, ui_model_settings as U
    tmp = Path(tempfile.mkdtemp(prefix='agent-runner-order-page-'))
    repo = fake_repo(tmp)
    (repo / 'runner.toml').write_text('[models]\norder = ["claude", "codex"]\nmove_on = true\n', encoding='utf-8')
    pi = tmp / 'pi'
    pi.mkdir()
    (pi / 'auth.json').write_text(json.dumps({'openai-codex': {'type': 'oauth', 'access': 'x'}}), encoding='utf-8')
    with mock.patch.dict(os.environ, {'PI_CODING_AGENT_DIR': str(pi)}), \
            mock.patch('agent_runner.antigravity.logged_in', lambda *a, **k: False):
        (tmp / 'set.json').write_text(json.dumps(U.settings()), encoding='utf-8')
    (tmp / 'd.js').write_text(DRIVER, encoding='utf-8')
    r = subprocess.run(['node', str(tmp / 'd.js'), str(W.PAGE), str(tmp / 'set.json')], capture_output=True, text=True,
                       timeout=60)
    check(r.returncode == 0, 'node draws the order row', r.stderr[-1500:])
    if r.returncode:
        return
    o = json.loads(r.stdout)
    row = o['row']
    check(row.index('1. claude') < row.index('2. codex') < row.index('copilot'), 'the ordered first, in order', row)
    check('copilot</b> · not logged in, skipped' in row and 'opacity' in row, 'no login: greyed, skipped', row)
    check('data-ordermove="-1" data-name="claude"' in row, 'up and down buttons', row)
    check('type="checkbox"' in o['sw'] and 'checked' in o['sw'], 'the switch, on', o['sw'])
    eq(o['moved'][0][:2], ['project', 'models.order'], 'a move is a draft change of models.order')
    check(o['moved'][0][2].startswith('codex\nclaude'), 'claude moved down', o['moved'])


if __name__ == '__main__':
    raise SystemExit(report([test, test_page]))
