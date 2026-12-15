#!/usr/bin/env python3
"""F546: a run starting in a project lists it on Runner Home, so Home's one page shows every run on this device.

    python3 tests/test_home_runs.py        (a temp config folder; under a second)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

TMP = Path(tempfile.mkdtemp(prefix='f546-'))
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(TMP / 'cfg')
from agent_runner import home as H  # noqa: E402


def two_runs_on_one_page():
    a, b = TMP / 'alpha', TMP / 'beta'
    for p in (a, b):
        p.mkdir()
        (p / 'runner.toml').write_text('', encoding='utf-8')
    reg = H.load_registry()
    reg['scan'] = [str(TMP / 'none')]
    H.save_registry(reg)
    check(H.note_run(a) and H.note_run(b), 'both runs are added')
    check(not H.note_run(a), 'a listed project is not added twice')
    eq(H.load_registry()['projects'].count(str(a.resolve())), 1, 'listed once')
    info = {a.resolve(): {'up': True, 'running': {1: 'F1'}}, b.resolve(): {'up': True, 'running': {1: 'B2', 2: 'C3'}}}
    row = lambda k, r: H.project_row(k, r, info=lambda root: info[root], facts=lambda root, run: {'link': True},
                                     needs=lambda root: (2 if root == a.resolve() else 0, []), plan=lambda root: {})
    rows = {r['name']: r for r in H.project_rows(row=row)}
    eq(sorted(rows), ['alpha', 'beta'], 'two runs on one page')
    eq(rows['alpha']['running'], ['F1'], "alpha's running task")
    eq(rows['beta']['running'], ['B2', 'C3'], "beta's running tasks")
    eq(rows['alpha']['needs'], 2, "alpha's needs-you count")
    check(rows['beta']['page'].startswith('p/'), "a link to beta's run page", rows['beta']['page'])
    H.remove_project(str(b))
    check(not H.note_run(b), 'a project the person removed from Home is not listed again')


def died_run_is_restarted():
    """B1161b: a run whose process is killed (no `run stopped` in its events) is started again, and run.log says why."""
    import json
    import signal
    import subprocess as sp
    import time
    from agent_runner.config import Config
    root = TMP / 'gamma'
    root.mkdir()
    sp.run(['git', 'init', '-q', str(root)], check=True)
    (root / 'runner.toml').write_text('', encoding='utf-8')
    os.environ['AGENT_RUNNER_REPO'] = str(root)
    notes = Config(root).notes('run.lock').parent
    events = notes / 'events.jsonl'
    events.write_text(json.dumps({'kind': 'run started'}) + '\n', encoding='utf-8')
    hold = ('import fcntl,sys,time; f=open(sys.argv[1],"a+"); fcntl.flock(f, fcntl.LOCK_EX); print("up", flush=True); '
            'time.sleep(600)')
    proc = sp.Popen([sys.executable, '-c', hold, str(notes / 'run.lock')], stdout=sp.PIPE, text=True)
    eq(proc.stdout.readline().strip(), 'up', 'the stand-in run holds its run lock')
    acts, said, pushed = [], [], []
    w = H.RunWatch(act=lambda r, n: acts.append((r, n)) or {'ok': True}, why=lambda since: 'Result: oom-kill',
                   events=lambda r: events, roots=lambda: [(root, 'unless-stopped')], log=said.append,
                   push=lambda line, r: pushed.append((line, r)))
    eq(w.look(), [], 'a run that is up is left alone')
    proc.send_signal(signal.SIGKILL)
    proc.wait(10)
    eq(w.look(), [root], 'the killed run is started again')
    eq(acts, [(root, 'start')], "with Home's start")
    eq(len(pushed), 1, 'B1161c: one push for the died run')
    check(pushed and 'oom-kill' in pushed[0][0] and 'gamma' in pushed[0][0], 'the push names the run and the cause',
          pushed)
    tail = Config(root).notes('run.log').read_text(encoding='utf-8').splitlines()[-20:]  # the page's log (LOG_TAIL)
    check(any('oom-kill' in ln for ln in tail), 'B1161c: the run page log tail shows the cause', tail)
    log = Config(root).notes('run.log').read_text(encoding='utf-8')
    check('died without a stop (Result: oom-kill)' in log, 'run.log says why', log)
    eq(w.look(), [], 'started once, not on every look')
    # a run a person stopped stays down
    proc = sp.Popen([sys.executable, '-c', hold, str(notes / 'run.lock')], stdout=sp.PIPE, text=True)
    proc.stdout.readline()
    w.look()
    proc.send_signal(signal.SIGKILL)
    proc.wait(10)
    with open(events, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'kind': 'run stopped'}) + '\n')
    eq(w.look(), [], 'a stopped run is not started again')
    eq(len(acts), 1, 'no second start')
    eq(len(pushed), 1, 'B1161c: no push for a run a person stopped')
    time.sleep(0)


if __name__ == '__main__':
    sys.exit(report([two_runs_on_one_page, died_run_is_restarted]))
