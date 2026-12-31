"""F884: merge health reads each ssh host's memory records for that host's runs."""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import hosts, project_hosts as ph  # noqa: E402
from agent_runner import merge_health_runs as mr  # noqa: E402
from agent_runner.merge_health import check  # noqa: E402

FAIL = []


def ok(cond, what):
    print(('ok   ' if cond else 'FAIL ') + what)
    if not cond:
        FAIL.append(what)


now = time.time()
held_text = '\n'.join(json.dumps(r) for r in [
    {'t': now - 600, 'kind': 'guard_kill', 'secs': 3600},
    {'t': now - 10 * 86400, 'kind': 'memory', 'secs': 99}])
T0 = now - 8 * 3600


def at(m, msg):
    return '=== ' + time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(T0 + m * 60)) + ' ' + msg


log_text = '\n'.join(x for i in range(4) for x in (
    at(i * 5, f'S{i}: finished; in the merge queue'),
    at(60 * i + 10, f'S{i}: the gate tests what changed since abc ([run] test_since)'),
    at(60 * i + 65, f'S{i}: merged, ticked')))


def fake_run(host, cmd):
    if 'held.jsonl' in cmd:
        return held_text
    return '@@@ /srv/p\n' + log_text + '\n'


hosts.known_hosts = lambda d: ['box']
hosts.scan = lambda h, d, run: []
ph.load = lambda: {'p': {'ssh': 'box', 'path': '/srv/p', 'machine': 'box'}}

held = {}
with tempfile.TemporaryDirectory() as tmp:
    logs = mr.gather(run=fake_run, log=lambda m: None, home=Path(tmp), held=held)
ok('p (box)' in logs, 'remote run read')
ok(len(held.get('p (box)', [])) == 1, "host's recent held record kept for its run")
_, found = check(logs, now, held)
mem = [f for f in found if f.get('key', '').endswith('slow-short')]
ok(bool(mem), 'short host is advised about memory')
held2 = {}
with tempfile.TemporaryDirectory() as tmp:
    mr.gather(run=lambda h, c: '' if 'held' in c else fake_run(h, c), log=lambda m: None, home=Path(tmp), held=held2)
ok(held2.get('p (box)') == [], 'host with no held log gives none')
sys.exit(1 if FAIL else 0)
