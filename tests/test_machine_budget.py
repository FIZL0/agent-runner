"""F859: the machine's build budget: pressure holds a start, a lone run starts anyway, jobs are shared."""
import os
import sys
import tempfile
import time
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import machine_budget as MB  # noqa: E402

FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    ok or FAILS.append(name)


def pressure(root, io, mem):
    for kind, v in (('io', io), ('memory', mem)):
        (root / kind).write_text(f'some avg10=0.00 avg60={v:.2f} avg300=0.00 total=1\n'
                                 f'full avg10=0.00 avg60=0.00 avg300=0.00 total=1\n')


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    root, d = t / 'pressure', t / 'budget'
    root.mkdir()
    check('avg60 read', (pressure(root, 85, 3), MB.avg60(root / 'io'))[1] == 85.0)
    check('no pressure files: no hold', MB.hold('/p/a', 2, 40, t / 'none', d) == '')
    MB.note('/p/b', 3, d)  # another run with live work
    said = []
    check('pressure past the limit holds a start', 'io pressure' in MB.hold('/p/a', 1, 40, root, d, said.append))
    check('said once', len(said) == 1 and (MB.hold('/p/a', 1, 40, root, d, said.append), len(said))[1] == 1)
    pressure(root, 5, 3)
    check('eased pressure releases it', MB.hold('/p/a', 1, 40, root, d) == '')
    pressure(root, 5, 90)
    check('memory pressure holds too', 'memory' in MB.hold('/p/a', 0, 40, root, d))
    check('limit 0 is off', MB.hold('/p/a', 0, 0, root, d) == '')
    lone = t / 'lone'
    MB.note('/p/a', 0, lone)
    check('the lone-run case starts anyway', MB.hold('/p/a', 0, 40, root, lone) == '')
    # a dead run's note counts for nothing
    (d / 'dead.json').write_text(json.dumps({'pid': 999999999, 'live': 50, 'at': time.time(), 'project': '/p/dead'}))
    check('dead run not counted', MB.live_counts(d).get('/p/dead') is None)
    check("dead run's note removed", not (d / 'dead.json').exists())
    # two runs share the cores: /p/b has 3 live, /p/a 1 → 16 // 4
    e = MB.jobs_env('/p/a', 1, {}, t, d, cores=16, home=t)
    check('two runs share the cores', e == {'CARGO_BUILD_JOBS': '4', 'MAKEFLAGS': '-j4'})
    check('alone gets all cores', MB.jobs('/p/x', 1, lone, 16) == 16)
    check('existing env jobs kept', MB.jobs_env('/p/a', 1, {'CARGO_BUILD_JOBS': '2', 'MAKEFLAGS': '-j3'}, t, d, 16, t) == {})
    (t / 'proj' / '.cargo').mkdir(parents=True)
    (t / 'proj' / '.cargo' / 'config.toml').write_text('[build]\njobs = 6\n')
    e = MB.jobs_env('/p/a', 1, {}, t / 'proj' / 'sub', d, 16, t)
    check("a project's cargo jobs kept", 'CARGO_BUILD_JOBS' not in e and e.get('MAKEFLAGS') == '-j4')
    (t / 'h' / '.cargo').mkdir(parents=True)
    (t / 'h' / '.cargo' / 'config.toml').write_text('[build]\njobs = 2\n')
    old = os.environ.pop('CARGO_HOME', None)
    check("the person's own cargo jobs kept", MB.cargo_sets_jobs(None, t / 'h'))
    old is not None and os.environ.__setitem__('CARGO_HOME', old)
    check('MAKEFLAGS other flags kept', MB.jobs_env('/p/a', 1, {'MAKEFLAGS': '-s'}, t, d, 16, t)['MAKEFLAGS'] == '-s -j4')

print('FAILED' if FAILS else 'all passed')
sys.exit(1 if FAILS else 0)
