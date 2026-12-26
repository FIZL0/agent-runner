"""F858b: pause --all / unpause --all."""
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner.pause_all import pause_all  # noqa: E402

FAIL = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAIL.append(name)


def proj(name, up, paused=False):
    return {'root': Path('/x') / name, 'name': name, 'run': {'up': up, 'paused': paused} if up else {'up': False}}


PROJS = [proj('a', True, True), proj('b', True, False), proj('c', False), proj('d', True, False)]


def run(pause, projs, failing=()):
    calls, out = [], io.StringIO()

    def act(root, name):
        calls.append((root.name, name))
        if root.name in failing:
            raise OSError('boom')
        return {'ok': True}
    return pause_all(pause, projs, act, out), calls, out.getvalue()


rc, calls, out = run(True, PROJS)
check('pause: only up, not paused runs', calls == [('b', 'pause'), ('d', 'pause')] and rc == 0)
check('pause: a line per run', out.count('paused') == 2)
rc, calls, out = run(False, PROJS)
check('unpause: only paused runs', calls == [('a', 'resume')] and rc == 0 and 'goes on' in out)
rc, calls, out = run(True, PROJS, failing=('b',))
check('one failing: others still done, exit 1', calls == [('b', 'pause'), ('d', 'pause')] and rc == 1
      and 'b: failed' in out and 'd: paused' in out)
rc, calls, out = run(False, [proj('b', True), proj('c', False)])
check('nothing to change: says so, exit 0', rc == 0 and not calls and 'no paused run' in out)

with tempfile.TemporaryDirectory() as d:
    env = dict(os.environ, HOME=d, XDG_CONFIG_HOME=d, XDG_RUNTIME_DIR=d,
               PYTHONPATH=str(Path(__file__).resolve().parent.parent))
    r = subprocess.run([sys.executable, '-m', 'agent_runner', 'unpause', '--all'], cwd=d, env=env,
                       capture_output=True, text=True, timeout=60)
    check('outside a repo: runs, exit 0', r.returncode == 0 and 'no paused run' in r.stdout)
    if r.returncode:
        print(r.stdout, r.stderr)

sys.exit(1 if FAIL else 0)
