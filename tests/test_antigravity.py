#!/usr/bin/env python3
"""F750: the Antigravity CLI as a session provider, with a fake `agy` on PATH: one session run in a worktree and
its result read, the login check, and the limits from `agy usage`."""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

from _check import check, eq, report

from agent_runner import antigravity as ag
from agent_runner import login

FAKE = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
if a[:2] == ['login', '--status']:
    sys.exit(0 if os.environ.get('FAKE_AGY_IN') else 1)
if a[:1] == ['usage']:
    print("Gemini Models\tWeekly Limit Remaining\t0%\t2026-12-17T04:06:48Z")
    print("\tFive Hour Limit Remaining\t100%\t2026-12-12T01:00:00Z")
    print("Claude and GPT models\tWeekly Limit Remaining\t50%\t2026-12-18T00:00:00Z")
    sys.exit(0)
open('args.json', 'w').write(json.dumps(a))
print(json.dumps({"type": "init", "cwd": os.getcwd()}))
print("not json")
print(json.dumps({"type": "step_update"}))
print(json.dumps({"conversation_id": "c1", "status": "SUCCESS", "response": "hi\n",
                  "usage": {"input_tokens": 12, "output_tokens": 3}}))
'''

tmp = Path(tempfile.mkdtemp(prefix='agy-test-'))
bindir = tmp / 'bin'
bindir.mkdir()
agy = bindir / 'agy'
agy.write_text(FAKE)
agy.chmod(agy.stat().st_mode | stat.S_IEXEC)
os.environ['PATH'] = f'{bindir}{os.pathsep}{os.environ["PATH"]}'
wt = tmp / 'wt'
wt.mkdir()

eq(ag.exe(), str(agy), 'the fake agy is found on PATH')
r = ag.run_session('do the task', wt, model='antigravity:opus', log=tmp / 'log')
check(r.ok, 'one session ends in SUCCESS', repr(r))
eq(r.response, 'hi\n', 'its response is read')
eq(r.conversation, 'c1', 'its conversation id is read')
eq(r.usage.get('output_tokens'), 3, 'its usage is read')
eq(r.events, 3, 'non-JSON lines are skipped')
args = (wt / 'args.json').read_text()
check('"stream-json"' in args and '"-p"' in args and '"gemini-4-hydrogen-high"' in args,
      'agy ran in the worktree with -p, stream-json and the tier mapped to an agy model', args)
check((tmp / 'log').read_text().startswith('{'), 'the raw stream is logged')

eq(ag.model_id('gemini-4-neon-low'), 'gemini-4-neon-low', 'a bare agy id goes as it is')
check(not ag.read_stream(['{"status":"ERROR","response":"x"}']).ok, 'a status other than SUCCESS is no success')

os.environ.pop('FAKE_AGY_IN', None)
check(not ag.logged_in(), 'agy login --status exit 1 is no login')
eq(login.login_of('antigravity', {})[0], False, 'login_of says antigravity has no login')
os.environ['FAKE_AGY_IN'] = '1'
check(ag.logged_in(), 'agy login --status exit 0 is a login')
eq(login.login_of('antigravity', {})[0], True, 'login_of says antigravity has a login')

lims = ag.usage()
eq(len(lims), 3, 'three limit rows read')
eq((lims[1].pool, lims[1].window, lims[1].left), ('Gemini Models', 'Five Hour Limit Remaining', 100),
   'a row with no pool is the last pool')
eq(ag.held_until(lims, 'gemini').isoformat(), '2026-12-17T04:06:48+00:00', 'a used-up window holds until its reset')
eq(ag.held_until(lims, 'claude'), None, 'a pool with some left holds nothing')


def slot_runs_task():
    """F775: a [models] role on antigravity runs a task's session in a slot through the fake agy, and a task whose
    pool is at 0% is parked until the reset."""
    import subprocess
    from _check import git
    from agent_runner import loop as LOOP, slots as SLOTS, state as RS
    from agent_runner.config import Config, cli_model, parse_model
    repo = tmp / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / '.gitignore').write_text('.runner/\nrunner.toml\n', encoding='utf-8')
    (repo / 'plan').mkdir()
    (repo / 'plan' / 'TODO.md').write_text('# TODO\n\n- [ ] **F1** write a.txt | files: a.txt\n', encoding='utf-8')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'start')
    (repo / 'runner.toml').write_text('[run]\n\n[models]\ncode = "antigravity:opus"\nkinds = { F = "antigravity:opus" }\n', encoding='utf-8')
    RS.init(repo)
    RS.share(C=Config(repo))
    eq(parse_model('antigravity:opus'), ('antigravity', 'opus'), 'a role may name antigravity')
    m = SLOTS.task_model('F1', 'opus', '')
    eq(m, 'antigravity:opus', 'the task settles on antigravity')
    check(cli_model(m) and SLOTS.backend_for(m) is SLOTS.AGY, 'its session runs on the agy backend')
    wt = SLOTS.worktree(1, 'main')
    argv = SLOTS.agent_argv('do task F1', 'sid-1', m, 90, 'slot1', cwd=wt)
    eq(argv[0], str(agy), 'the slot starts agy')
    p = subprocess.run(argv, cwd=str(wt), capture_output=True, text=True, timeout=60)
    eq(p.returncode, 0, 'agy ran the task to its end')
    check(ag.read_stream(p.stdout.splitlines()).ok, 'its session ended in SUCCESS', p.stdout)
    a = (wt / 'args.json').read_text()
    check('do task F1' in a and 'gemini-4-hydrogen-high' in a, 'agy got the brief and the mapped model', a)
    ag._usage_seen[:] = [0.0, []]
    check(LOOP.park_agy('F1', '', 'opus'), 'a used-up Gemini pool parks the task')
    eq(ag.parked_tasks(), {'F1'}, 'it is picked over until the reset')
    from datetime import datetime as D, timezone as Z
    ag.PARKED['F1'] = D(2000, 1, 1, tzinfo=Z.utc)
    eq(ag.parked_tasks(), set(), 'a passed reset frees it')
    (repo / 'runner.toml').write_text('[run]\n\n[models]\ncode = "antigravity:gpt-5"\nkinds = { F = "antigravity:gpt-5" }\n', encoding='utf-8')
    RS.share(C=Config(repo))
    check(not LOOP.park_agy('F1', '', 'opus'), 'a pool with some left starts it')


slot_runs_task()

raise SystemExit(report([]))
