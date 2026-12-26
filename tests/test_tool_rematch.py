#!/usr/bin/env python3
"""B1193: a [run.tools] entry added or changed later picks up the CONFIRM tasks and by-hand checks it can run.

    python3 tests/test_tool_rematch.py        (temp files, a second)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from _check import check, eq, has, report

from agent_runner import outcome, plan as P, tool_rematch as R  # noqa: E402

PLAN = '''# TODO

### Next

- [~] **T59** Check lumen on Apollo BLOCKED: CONFIRM: Start Apollo, connect lumen and see the stream play
- [~] **T60** Pick a colour BLOCKED: DECIDE: Which colour, Apollo red or blue? [Red / Blue]
- [~] **T61** Log in BLOCKED: CONFIRM: Log in to Apollo with your password and see the home page
- [ ] **T62** open
- [~] **T63** Apollo key BLOCKED: BLOCKED: Add the Apollo key; ssh apollo failed
'''
F59 = ('Run a Host command against Apollo and see it answer; the windows-vm must not be started by agents, '
       'so a person runs it')
IPHONE = 'Open the Lite app on the iPhone and see the test host list'


class C:
    def __init__(self, tmp: Path, tools: dict):
        self.root = tmp
        self.run = {'tools': tools, 'rules': ''}
        (tmp / 'AGENTS.md').write_text('Never start windows-vm from a session.\n', encoding='utf-8')

    def notes(self, *parts):
        f = self.root / 'notes' / Path(*parts)
        f.parent.mkdir(parents=True, exist_ok=True)
        return f


APOLLO = {'label': 'Apollo test host', 'check': 'ssh apollo true'}
IPHONE_TOOL = {'label': 'iPhone 15 Pro', 'check': 'true'}


def setup(tmp: Path, tools: dict, checks: dict):
    c = C(tmp, tools)
    todo = tmp / 'TODO.md'
    todo.write_text(PLAN, encoding='utf-8')
    outcome._file(c, outcome.HAND).write_text(json.dumps({'items': {
        t: {'title': t, 'checks': chs, 'settled': True} for t, chs in checks.items()}}), encoding='utf-8')
    added: list[list[str]] = []

    def add(argv):
        added.append(argv)
        return f'T{100 + len(added)}'

    def reopen(branch, picks):
        for tid, name, why in picks:
            R.apply_confirm(tid, name, why, todo=todo)
        return [p[0] for p in picks]
    return c, todo, added, add, reopen


def t_replay():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        tools = {'iphone15': IPHONE_TOOL}
        c, todo, added, add, reopen = setup(tmp, tools, {'F59': [F59], 'F70': [IPHONE]})
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)  # the iPhone tool, seen first: queues the iPhone check
        eq([a[a.index('--needs') + 1] for a in added], [], 'F855: a phone check is not queued with needs: iphone15')
        added.clear()
        tools['apollo'] = APOLLO  # apollo added later
        got = R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        eq(got, ['T59'], 'T59 reopened')
        text = todo.read_text(encoding='utf-8')
        has(text, r'- \[ \] \*\*T59\*\*.*needs: apollo', 'T59 open with needs: apollo')
        has(text, r'T59.*Apollo test host', 'the note names the tool')
        check('BLOCKED: DECIDE' in text, 'a DECIDE is left alone')
        check('- [~] **T61**' in text, 'a CONFIRM asking a log in stays with the person')
        eq(len(added), 1, 'one check queued')
        check(added and added[0][added[0].index('--needs') + 1] == 'apollo' and 'F59' in added[0][1],
              'F59 queued with needs: apollo despite its windows-vm words')
        items = outcome._read(c, outcome.HAND)['items']
        check('F59' not in items, 'F59 leaves the list once queued')
        added.clear()
        eq(R.round_('main', c=c, reopen=reopen, add=add, todo=todo), [], 'unchanged tools: nothing in a second round')
        eq(added, [], 'and nothing queued')


def t_iphone_test_host_left():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        tools = {'iphone15': IPHONE_TOOL}
        c, todo, added, add, reopen = setup(tmp, tools, {})
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        outcome._file(c, outcome.HAND).write_text(json.dumps({'items': {'F70': {'title': 'x', 'checks': [IPHONE]}}}))
        tools['apollo'] = APOLLO
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        eq(added, [], 'an iPhone check naming "test host" is not queued on apollo')
        check('F70' in outcome._read(c, outcome.HAND)['items'], 'and stays on the list')


def t_changed_and_edges():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        tools = {'apollo': dict(APOLLO)}
        tried = 'Apollo: tried there, it did not answer'
        forbid = 'Start the windows-vm and see it boot'
        c, todo, added, add, reopen = setup(tmp, tools, {'F80': [tried], 'F81': [forbid]})
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        eq([a[1] for a in added if 'T59' in a[1]], [], 'a CONFIRM is no add')
        check(not any('F80' in a[1] or 'F81' in a[1] for a in added), 'tried there and forbidden tool stay')
        tools['windows-vm'] = {'label': 'Windows VM'}
        added.clear()
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        check(not any('F81' in a[1] for a in added), 'the matched tool itself forbidden: kept by hand')
        eq(R.match(forbid, tools, {'windows-vm': 'x'}, []), 'windows-vm', 'unforbidden, F81 would match windows-vm')
        eq(R.match(forbid, tools, {'windows-vm': 'x'}, ['windows-vm']), '', 'so the forbidding holds it')
        eq(R.match('Log in to Apollo and see the page', tools, {'apollo': 'x'}, []), '', 'PERSON_ONLY by-hand stays')
        check('- [~] **T63**' in todo.read_text(encoding='utf-8'), 'a BLOCKED ask is left alone')
        # T59 already reopened, now back as CONFIRM for the same digest: not again
        picks = R.confirm_picks([('CONFIRM', 'T59', '', 'Start Apollo, connect lumen', '', 'x', False)], tools,
                                {'apollo': R.digest(tools['apollo'])}, [], R.read(c))
        eq(picks, [], 'back as CONFIRM: not queued again for the same digest')
        tools['apollo']['connect'] = 'ssh apollo'
        new = R.changed(tools, R.read(c))
        eq(list(new), ['apollo'], 'a changed tool is new again')
        picks = R.confirm_picks([('CONFIRM', 'T59', '', 'Start Apollo, connect lumen', '', 'x', False)], tools, new, [],
                                R.read(c))
        eq([p[:2] for p in picks], [('T59', 'apollo')], 'a changed tool matches anew')
        eq(R.confirm_picks([('CONFIRM', 'T9', '', 'Start Apollo', '', 'x', True)], tools, new, [], {}), [],
           'a shelved ask is left alone')


def t_failed_commit_retried():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        c, todo, added, add, _ = setup(tmp, {'apollo': APOLLO}, {})
        R.round_('main', c=c, reopen=lambda b, p: [], add=add, todo=todo)
        check('apollo' not in (R.read(c).get('digests') or {}), 'no commit: the digest is not saved')
        got = R.round_('main', c=c, reopen=lambda b, p: [x[0] for x in p], add=add, todo=todo)
        eq(got, ['T59'], 'the next round tries again')
        check('apollo' in R.read(c)['digests'], 'then the digest is saved')


def t_failed_add_retried():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        c, todo, added, add, reopen = setup(tmp, {'apollo': APOLLO}, {'F59': [F59]})
        R.round_('main', c=c, reopen=reopen, add=lambda argv: '', todo=todo)
        check('apollo' not in (R.read(c).get('digests') or {}), 'a check not queued: the digest is not saved')
        check('F59' in outcome._read(c, outcome.HAND)['items'], 'and the check stays listed')
        R.round_('main', c=c, reopen=reopen, add=add, todo=todo)
        eq(len(added), 1, 'the next round queues it')
        check('F59' not in outcome._read(c, outcome.HAND)['items'], 'then it leaves the list')


if __name__ == '__main__':
    sys.exit(report([t_replay, t_iphone_test_host_left, t_changed_and_edges, t_failed_commit_retried, t_failed_add_retried]))
