#!/usr/bin/env python3
"""F781: a task tried this run that stopped says why, what to do next, and `plan retry` starts it again.

    python3 tests/test_tried_why.py        (a temp repo, a few seconds)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import RUN, check, eq, git, has, report

from agent_runner import land, plan as P, state, tried_why as T, ui_model_controls as UC, ui_model_queue as Q  # noqa: E402
from _web import logic_js  # noqa: E402

TODO = """# TODO

### Next

- [ ] **T1** first thing | files: a.py
- [ ] **T2** second thing | files: b.py
- [ ] **T3** third thing | files: c.py

### Parked

### Stretch
"""
TOML = '[run]\ntest = "true"\nremote = false\nmin_free_gb = 0\n'
EVENTS = [
    {'time': '2026-01-01T10:00:00', 'kind': 'parked', 'id': 'T1', 'text': 'T1: not merged',
     'why': 'the repair session fixed clippy, and the gate failed again: error[E0308]: mismatched types in the build',
     'wip': 'wip/T1'},
    {'time': '2026-01-01T10:05:00', 'kind': 'part landed', 'id': 'T2', 'text': 'T2: merged, blocked'},
]


def cmd(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(RUN), *args], cwd=state.ROOT, capture_output=True, text=True,
                          env={**os.environ, 'AGENT_RUNNER_REPO': str(state.ROOT)}, encoding='utf-8')


def test_words():
    print('the failing step, its line and the next step, from the last end event')
    rows = T.tried_rows(['T1', 'T2', 'T3'], EVENTS)
    eq(rows['T1']['step'], 'build', 'clippy repaired, then the build failed: the build is what still fails')
    eq(rows['T1']['next'], 'retry from wip/T1 and fix the build', 'retry from its wip branch')
    has(rows['T1']['why'], 'mismatched types', 'the key error line')
    eq(rows['T2']['next'], 'retry to finish the part that is left', 'part done')
    eq(rows['T3']['next'], 'retry it, or drop it', 'no record')
    eq(T.step_of('parked', 'the tests fail after the merge: 1 FAILED'), 'tests', 'tests')
    eq(T.step_of('parked', 'cargo build failed'), 'build', 'build')
    eq(T.step_of('parked', 'the system is running low on memory'), 'memory watch', 'memory')
    eq(T.recommend('left', 'tests'), 'needs you: read why, then answer it under Needs you or retry', 'left')
    eq(T.log_of('the fix session aborted the merge; its reason is in /x/notes/fix-T1.log'), '/x/notes/fix-T1.log', 'log')
    has(T.retry_note(rows['T1'], 'look at main.rs'), r'^retry: last attempt stopped at build: .*; next: retry from wip/T1.*; look at main.rs$', 'note')
    eq(T.step_of('parked', 'gate failed: FAILED (failures=1)'), 'tests', 'B1154: a unittest failure is tests')
    eq(T.about({'kind': 'parked', 'why': 'FAILED (errors=2)'})['next'], 'retry and fix the failing tests', 'B1154: next')
    eq(T.step_of('parked', 'tests/test_x.py: AssertionError'), 'tests', 'B1154: an assertion is tests')
    eq(T.step_of('parked', 'clippy: warning; see the latest room'), 'clippy', 'no step in latest or room')


def test_row_and_button():
    print('the queue row of a tried task carries why and next, and Retry fits it alone')
    state.C.notes('events.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in EVENTS), encoding='utf-8')
    rows = {q['id']: q for q in Q.queue_rows(P.lines(state.C.todo), {'tried': ['T1']})}
    check('tried' in rows['T1'] and 'tried' not in rows['T2'], 'only the tried one', rows['T1'])
    retry = next(c for c in UC.RUN_CONTROLS if c['key'] == 'queue_retry')
    check(retry['fits'](rows['T1']) and not retry['fits'](rows['T2']), 'Retry fits the tried row')
    eq(retry['argv'], ('plan', 'retry', '{id}'), 'it runs plan retry')
    eq(logic_js([['planWords', rows['T1'], [], []]])[0][:18], 'Stopped this run: ', 'the row says it stopped')


def test_merge_row_word():
    """T143: rows.map(mergeRow) handed map's index to mergeRow as its word: Work's merge rows read '1', '2'"""
    import re
    pages = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
    bad = [p.name for p in pages.glob('*.js') if re.search(r'\.map\(mergeRow\)', p.read_text())]
    eq(bad, [], 'no page file maps mergeRow directly (the index would be its word)')


def test_merge_queue():
    print('B1156: a tried task that finished and waits in the merge queue says so, with its place and gate')
    import time
    st = {'tried': ['T3'], 'merging': [], 'merge_queue': {'gates': 2, 'entries': [
        {'id': 'T2', 'state': 'passed'}, {'id': 'T3', 'state': 'testing', 'since': time.time() - 900}]}}
    out = T.status_block(st, P.lines(state.C.todo))
    has(out, r'T3: in the merge queue \(#2: Gate running 15 min\)', 'status: in the merge queue, place and gate')
    check('no reason was recorded' not in out, 'status: not stopped with no reason', out)
    st['merge_queue']['entries'] = [{'id': 'T1', 'state': 'passed'}]
    st['merging'] = ['T3']
    has(T.status_block(st, P.lines(state.C.todo)), r'T3: in the merge queue', 'status: merging without a queue')
    snap = {'merge_queue': {'gates': 2, 'running': 1, 'rows': [
        {'id': 'T2', 'place': 1, 'state': 'passed', 'words': 'Passed, waits for the one ahead'},
        {'id': 'T3', 'place': 2, 'state': 'testing', 'words': 'Gate running 15 min'}]}}
    eq(logic_js([['mqWords', snap, 'T3'], ['mqWords', snap, 'T2'], ['mqWords', snap, 'T9']]),
       ['Merge queue #2 · gate running 15 min', 'Merge queue #1 · passed, waits for the one ahead', ''], 'page words')


def test_retry():
    print('plan retry notes the task, which puts it back in the pool of the same run')
    tried, closed = {'T1'}, set()
    land.retry_reopened(tried, closed, 'main')
    eq(tried, {'T1'}, 'tried: held back')
    r = cmd('plan', 'retry', 'T1', 'look at main.rs')
    eq(r.returncode, 0, f'retry ran {r.stderr}')
    has(r.stdout, 'queued again: retry from wip/T1', 'says the next step')
    line = P.section(state.C.todo, 'T1')[0]
    has(line, 'retry: last attempt stopped at build', 'the note is on its line, so its brief carries it')
    has(git(state.ROOT, 'log', '-1', '--format=%s'), 'retry T1', 'committed')
    land.retry_reopened(tried, closed, 'main')
    eq(tried, set(), 'back in the pool')
    print('B1153: a task parked PARK_LIMIT times: a Retry is the go-ahead, the parks no longer block it')
    from agent_runner import sched
    for w in ('wip/T1', 'wip/T1-2', 'wip/T1-3'):
        git(state.ROOT, 'branch', w)
    eq(len(sched.parked_attempts().get('T1', [])), sched.PARK_LIMIT, 'parked three times: would block on a person')
    r = cmd('plan', 'retry', 'T1')
    eq(r.returncode, 0, f'second retry ran {r.stderr}')
    eq(sched.parked_attempts().get('T1', []), [], 'after Retry the earlier parks are forgiven')
    r = cmd('plan', 'retry', 'Z9')
    check(r.returncode != 0, 'no such task is refused', r.stdout)
    P.block('T2', 'needs the rest', todo=state.C.todo)
    git(state.ROOT, 'commit', '-qam', 'block T2')
    rows = {q['id']: q for q in Q.queue_rows(P.lines(state.C.todo), {'tried': ['T2']})}
    eq(rows['T2']['tried']['next'], 'retry to finish the part that is left', 'a part-done blocked row has it too')
    r = cmd('plan', 'retry', 'T2')
    eq(r.returncode, 0, f'retry of a blocked one ran {r.stderr}')
    check(P.section(state.C.todo, 'T2')[0].startswith('- [ ] **T2**'), 'it is open again', P.section(state.C.todo, 'T2')[0])
    eq(T.lines([], EVENTS), [], 'status: nothing tried, no lines')
    has('\n'.join(T.lines(['T2'], EVENTS)), r'plan retry T2', 'status gives the command')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    os.environ['AGENT_RUNNER_DEVICES'] = str(tmp / 'devices')
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    for n, text in (('plan/TODO.md', TODO), ('plan/DONE.md', '# DONE\n'), ('runner.toml', TOML), ('.gitignore', '.runner/\n')):
        (repo / n).write_text(text, encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    os.environ['AGENT_RUNNER_REPO'] = str(repo)
    state.init(repo)
    return report([test_words, test_row_and_button, test_merge_queue, test_merge_row_word, test_retry])


if __name__ == '__main__':
    sys.exit(main())
