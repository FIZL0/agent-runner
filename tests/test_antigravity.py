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

# B1354: a used-up pool is a cap: fallback parks antigravity till the reset, and login:antigravity waits for it
from datetime import datetime, timedelta, timezone  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from agent_runner import fallback, state as state_m, until as U  # noqa: E402
soon = (datetime.now(timezone.utc) + timedelta(hours=3)).replace(microsecond=0)
past = '2020-01-01T00:00:00Z'
cl = ag.read_usage(f"Gemini Models\tWeekly Limit Remaining\t0%\t{soon.isoformat().replace('+00:00', 'Z')}\n"
                   "Claude and GPT models\tWeekly Limit Remaining\t50%\t2099-01-01T00:00:00Z\n")
got = ag.cap(cl, 'antigravity:opus')
check(bool(got) and abs(got[0] - soon.timestamp()) < 1, 'a 0% Gemini window caps a Gemini model till its reset', repr(got))
eq(ag.cap(cl, 'antigravity:claude-sonnet-4-6'), None, 'the Claude and GPT pool with some left is no cap')
eq(ag.cap(ag.read_usage(f"Gemini Models\tWeekly\t0%\t{past}\n")), None, 'a reset already past is no cap')
notes = tmp / 'notes'
notes.mkdir()
state_m.C = SimpleNamespace(notes=lambda n: notes / n, providers={}, run={'agent': 'claude'}, root=tmp)
ag.note_cap('antigravity:opus', cl)
check(fallback.capped_now().get('antigravity', 0) >= soon.timestamp() - 1,
      'note_cap parks antigravity in capped.json till the reset')
real_usage = ag.usage
ag.usage = lambda timeout=30: cl
st, words = U.run('login:antigravity', state_m.C)
eq(st, U.NOT_YET, 'login:antigravity waits while its usage is used up: ' + words)
ag.usage = lambda timeout=30: ag.read_usage(f"Gemini Models\tWeekly\t40%\t{past}\n")
eq(U.run('login:antigravity', state_m.C)[0], U.PASSED, 'login:antigravity passes once usage is left')
ag.usage = real_usage

# F919: token counts from the stream's usage, and --effort passed through run_session
r = ag.read_stream(['{"type":"init","conversation_id":"c"}',
                    '{"status":"SUCCESS","response":"hi","usage":{"input_tokens":12253,"output_tokens":23,'
                    '"thinking_tokens":21,"cache_read_tokens":0,"total_tokens":12276}}'])
eq(ag.tokens(r)['total_tokens'], 12276, 'tokens reads total from the stream usage')
eq(ag.tokens(r)['input_tokens'], 12253, 'tokens reads input')
eq(ag.tokens({'input_tokens': 5, 'output_tokens': '2'})['total_tokens'], 7, 'a missing total is summed')
eq(ag.tokens(ag.Result())['total_tokens'], 0, 'no usage is zero tokens')
seen = {}
real_run = ag.subprocess.run
ag.subprocess.run = lambda cmd, **kw: seen.setdefault('cmd', cmd) and SimpleNamespace(
    returncode=0, stdout='{"status":"SUCCESS","response":"ok"}\n', stderr='')
got = ag.run_session('p', tmp, 'antigravity:opus', effort='high')
ag.subprocess.run = real_run
check('--effort' in seen['cmd'] and seen['cmd'][seen['cmd'].index('--effort') + 1] == 'high',
      'run_session passes --effort', repr(seen.get('cmd')))
check(got.ok, 'run_session reads the result')

# F881a: [models] provider = 'antigravity' is accepted, and a role (code/fix/control) resolves to an agy command
from agent_runner import config as CF
from agent_runner import setting_words
eq(CF.model_provider('antigravity'), 'antigravity', 'model_provider accepts antigravity')
eq(CF.model_tiers({})['antigravity'], ag.TIERS, 'config tiers for antigravity match antigravity.TIERS')
for role_value in ('opus', 'sonnet', 'haiku'):
    settled = CF.claude_model(CF.on_provider(role_value, 'antigravity', CF.model_tiers({})))
    eq(settled, f'antigravity:{ag.TIERS[role_value]}', f'{role_value} settles on antigravity')
    cmd = CF.cli_command(settled, 'go')
    check(cmd is not None and Path(cmd[0]).name == 'agy' and cmd[cmd.index('--model') + 1] == ag.TIERS[role_value],
          f'{role_value} role resolves to an agy command', repr(cmd))
    check(not CF.harness_model(settled), 'an antigravity role does not run through the harness loop')
eq(CF.cli_command('opus', 'go'), None, 'a claude role has no CLI command')
eq(setting_words.words('models', 'provider').get('antigravity'), 'Antigravity', 'settings label Antigravity')

raise SystemExit(report([]))
