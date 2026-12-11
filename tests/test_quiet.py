"""B1097: a gate or fix session is stopped when it hangs (no output, no CPU), not when it is slow but busy."""
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests._check import check, eq, report  # noqa: E402
from agent_runner import quiet  # noqa: E402


def start(code: str, out: Path):
    fh = open(out, 'w')
    return sp.Popen([sys.executable, '-c', code], stdout=fh, stderr=sp.STDOUT, start_new_session=True), fh


def ends(code: str, out: Path, idle: float, total: float):
    p, fh = start(code, out)
    t0 = time.time()
    try:
        quiet.communicate(p, total, out, idle, poll=0.2)
        return 'ended', p.returncode, time.time() - t0
    except quiet.Quiet as e:
        p.kill()
        p.wait()
        return e.rule, None, time.time() - t0
    finally:
        fh.close()


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / 'gate.out'
    print('a busy gate (CPU, no output) runs past the idle limit and passes')
    busy = 'import time\nt=time.time()\nwhile time.time()-t<3: pass\n'
    rule, rc, took = ends(busy, out, idle=1.2, total=30)
    eq((rule, rc), ('ended', 0), 'busy with CPU only: not stopped')
    check(took >= 2.5, 'it ran longer than the idle limit', took)
    print('a gate that only prints now and then is busy too')
    talk = 'import time,sys\nfor i in range(6):\n    print(i, flush=True); time.sleep(0.5)\n'
    eq(ends(talk, out, idle=1.2, total=30)[:2], ('ended', 0), 'output keeps it going')
    print('a silent hung gate is stopped by the idle rule, long before the total limit')
    rule, rc, took = ends('import time\ntime.sleep(60)\n', out, idle=1.2, total=30)
    eq(rule, 'idle', 'stopped as hung')
    check(took < 10, 'soon after the idle limit', took)
    print('the total limit stays as the backstop')
    eq(ends('import time\nwhile True: print(1, flush=True); time.sleep(0.1)\n', out, idle=1.2, total=2)[0], 'total',
       'a busy one is stopped at the total limit')
    print('the log says which rule fired')
    check('no output and no CPU' in quiet.said('idle', 900, 14400), 'idle words')
    check('total limit of 14400s' in quiet.said('total', 900, 14400), 'total words')

    print('the run reads the settings, and fix_timeout can be set again')
    from agent_runner import config
    eq((config.DEFAULTS['run']['idle_timeout'], config.DEFAULTS['run']['gate_timeout'] > 3600), (900, True), 'defaults')
    check('fix_timeout' not in config.FIXED, 'fix_timeout is not fixed')

sys.exit(report([]))
