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

raise SystemExit(report([]))
