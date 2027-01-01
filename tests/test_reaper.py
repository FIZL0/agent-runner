"""B1314: what a session or a gate starts ends with it (agent_runner/reaper.py)."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _check import FAILED, ROOT, check

from agent_runner import gate_pool, plat, reaper

# A child that hides as Chromium does: its own session, no environment, its starter gone.
HIDE = ('import os,sys,time\n'
        'if os.fork(): os._exit(0)\n'
        'os.setsid()\n'
        'if os.fork(): os._exit(0)\n'
        'n = os.open(os.devnull, os.O_RDWR); [os.dup2(n, i) for i in (0, 1, 2)]\n'
        'os.execve(sys.executable, [sys.executable, "-c", '
        '"import os,sys,time; open(sys.argv[1],\'w\').write(str(os.getpid())); time.sleep(120)", *sys.argv[1:]], '
        'dict(e.split("=", 1) for e in sys.argv[2:] if "=" in e))\n')


def wait_pid(f: Path) -> int:
    end = time.monotonic() + 60  # T301: only a deadline for a broken run; starting Python under load can take seconds
    while time.monotonic() < end:
        if f.exists() and f.read_text():
            return int(f.read_text())
        time.sleep(0.05)
    return 0


def gone(pid: int, s: float = 8) -> bool:
    end = time.monotonic() + s
    while time.monotonic() < end:
        if not plat.alive(pid):
            return True
        time.sleep(0.05)
    return False


def hidden(tmp: Path, name: str, *extra: str) -> str:
    (tmp / 'hide.py').write_text(HIDE)
    return ' '.join([sys.executable, str(tmp / 'hide.py'), str(tmp / name), *extra])


def test_gate(tmp: Path) -> None:
    print('a gate command: its exit code, and what it left detached is ended')
    p = subprocess.run(reaper.gate_argv(f'{hidden(tmp, "g1")}; while [ ! -s {tmp}/g1 ]; do sleep .05; done; exit 3'),
                       capture_output=True, text=True, timeout=30)
    check(p.returncode == 3, f'the exit code is the command\'s ({p.returncode}, {p.stderr[-300:]})')
    check(gone(wait_pid(tmp / 'g1'), 1), 'its detached process is gone when it returns')
    check('left running' in p.stdout + p.stderr, 'it says what it ended')
    p = subprocess.run(reaper.gate_argv('echo out; true'), capture_output=True, text=True, timeout=30)
    check((p.returncode, p.stdout) == (0, 'out\n'), 'a clean command adds nothing')


def test_gate_term(tmp: Path) -> None:
    print('a gate that is stopped ends its detached processes too')
    p = subprocess.Popen(reaper.gate_argv(f'{hidden(tmp, "g2")}; sleep 100'), start_new_session=True)
    pid = wait_pid(tmp / 'g2')
    os.killpg(p.pid, signal.SIGTERM)
    check(p.wait(15) == 143, f'it exits as ended by SIGTERM ({p.returncode})')
    check(pid and gone(pid, 1), 'its detached process is gone')


def test_gate_asked_again(tmp: Path) -> None:
    print('B1344: a gate told to stop again and again, or as it ends, still ends all it started, before a forced stop')
    stubborn = f'(trap "" TERM; exec {hidden(tmp, "NAME")}) & '
    for name, cmd, wait in (('s1', 'sleep 100', 0), ('s2', f'while [ ! -s {tmp}/s2 ]; do sleep .05; done', 0.3)):
        p = subprocess.Popen(reaper.gate_argv(stubborn.replace('NAME', name) + cmd), start_new_session=True)
        pid = wait_pid(tmp / name)
        time.sleep(wait)
        began = time.monotonic()
        while p.poll() is None and time.monotonic() - began < 15:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except OSError:
                break
            time.sleep(0.1)
        took = time.monotonic() - began
        check(p.wait(15) in (0, 143), f'{name}: it ends as it should ({p.returncode})')
        check(pid and gone(pid, 1), f'{name}: its detached process, deaf to SIGTERM, is gone')
        # T301: not a wall-clock bound near 1.5 s, which a loaded machine misses: it took the short grace once told
        # to stop (well under GRACE), and that grace is short of the forced stop by design.
        check(name != 's1' or took < reaper.GRACE, f'{name}: it used the short grace once told to stop ({took:.1f} s)')
    check(reaper.STOP_GRACE < 1.0, 'the grace once told to stop ends before a forced stop (1.5 s) would kill it')


def test_pool(tmp: Path) -> None:
    print('a pool gate runs under it')
    pool = gate_pool.GatePool
    g = gate_pool._Gate(1, tmp)
    fake = type('P', (), {'lock': __import__('threading').Lock(), 'timeout': 30})()
    code, _ = pool._shell(fake, g, f'{hidden(tmp, "g3")}; while [ ! -s {tmp}/g3 ]; do sleep .05; done')
    check(code == 0 and gone(wait_pid(tmp / 'g3'), 1), 'its detached process is gone')


def shim(tmp: Path, stem: str, script: str) -> subprocess.Popen:
    job = tmp / f'{stem}.job'
    job.write_text(json.dumps({'argv': ['sh', '-c', script], 'cwd': str(tmp), 'env': {},
                               'marker': str(tmp / f'{stem}.live'), 'log': str(tmp / f'{stem}.log')}))
    return subprocess.Popen([sys.executable, str(ROOT / 'run'), 'run', '--slot-shim', str(job)], cwd=str(ROOT),
                            stdout=subprocess.DEVNULL, start_new_session=True)


def test_session(tmp: Path) -> None:
    print('a slot\'s or chat\'s detached process ends with it; a chat\'s run or page lives on')
    keep = f'{reaper.KEEP_ENV}=1'
    for stem in ('slot1', 'control1'):
        a, b = tmp / f'{stem}a', tmp / f'{stem}b'
        p = shim(tmp, stem, f'{hidden(tmp, a.name)}; {hidden(tmp, b.name, keep)}; '
                            f'while [ ! -s {a} ] || [ ! -s {b} ]; do sleep .05; done')
        p.wait(40)
        check(gone(wait_pid(a), 1), f'{stem}: the detached process is gone')
        kept = plat.alive(wait_pid(b))
        check(kept == (stem == 'control1'), f'{stem}: one marked to outlive a chat is {"kept" if kept else "ended"}')
        if kept:
            os.kill(wait_pid(b), signal.SIGKILL)
        check((tmp / f'{stem}.exit').exists(), f'{stem}: how it ended is written')


def test_fix_session(tmp: Path) -> None:
    print('B1351: a fix or repair session\'s detached process ends with it, also when it times out')
    from agent_runner import merge
    from types import SimpleNamespace
    old = merge.fix_cmd, merge.C, merge.env_vars, merge.slot_env
    merge.C, merge.env_vars, merge.slot_env = SimpleNamespace(run={'idle_timeout': 600}), lambda _e: {}, lambda _s: {}
    C = merge.C
    try:
        for name, tail, timeout in (('f1', 'exit 0', 600), ('f2', 'sleep 300', 3)):
            f = tmp / name
            merge.fix_cmd = lambda _p, s=f'{hidden(tmp, name)}; while [ ! -s {f} ]; do sleep .05; done; {tail}': ['sh', '-c', s]
            C.run['fix_timeout'] = timeout
            with open(tmp / f'{name}.log', 'w') as fh:
                try:
                    code = merge.fix_session('fix', tmp, fh)
                except subprocess.TimeoutExpired:
                    code = None
            check(code == (0 if name == 'f1' else None), f'{name}: it ended as its command did ({code})')
            pid = wait_pid(f)
            check(gone(pid, 2), f'{name}: its detached process is gone')
            if plat.alive(pid):
                os.kill(pid, signal.SIGKILL)
    finally:
        merge.fix_cmd, merge.C, merge.env_vars, merge.slot_env = old


def test_keep_mark(tmp: Path) -> None:
    print('spawn_detached marks what outlives its starter; a session does not pass the mark on')
    out = tmp / 'env'
    plat.spawn_detached([sys.executable, '-c', f'import os; print(os.environ.get("{reaper.KEEP_ENV}"))'], out=out).wait(20)
    check(out.read_text().strip() == '1', 'marked')
    os.environ[reaper.KEEP_ENV] = '1'
    try:
        shim(tmp, 'slot2', f'echo "mark:[${reaper.KEEP_ENV}]" > {tmp}/mark').wait(40)
    finally:
        del os.environ[reaper.KEEP_ENV]
    check((tmp / 'mark').read_text().strip() == 'mark:[]', 'the session\'s own processes are not')


def test_runner_argv() -> None:
    print('a run typed in a chat\'s shell is known by its command; other commands are not')
    for argv, want in ((['python3', '/r/agent-runner/run', 'run', '--force'], True), (['py', '-m', 'agent_runner', 'home', 'serve'], True),
                       (['py', '/b/agent-runner', 'run', '5'], True), (['py', '/b/agent-runner'], True),
                       (['py', '/b/agent-runner', 'plan', 'x'], False), (['npm', 'run', 'dev'], False),
                       (['cargo', 'run'], False), (['bash', '-c', 'agent-runner run 5; sleep 9'], False)):
        check(bool(reaper.RUNNER.search('\0'.join(argv) + '\0')) == want, f'{" ".join(argv)}: {want}')


def test_stale_headless() -> None:
    print('a headless browser whose starter ended goes once it and the session were quiet for half an hour')
    me = os.getpid()
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', '--headless'])
    q = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    try:
        time.sleep(0.3)
        seen: dict = {}
        long = reaper.HEADLESS_IDLE
        check(reaper.stale_headless(seen, 0, long, 0.0) == [], 'not when first seen')
        check(reaper.stale_headless(seen, 0, 10.0, long) == [], 'not while the session works')
        check(reaper.stale_headless(seen, p.pid, long, long) == [], 'never the session\'s own process')
        reaper.stale_headless(seen, 0, long, 0.0)
        check(reaper.stale_headless(seen, 0, long, long) == [p.pid], 'then it alone')
        check({p.pid, q.pid} <= set(reaper.below(me)), 'both are below this process')
    finally:
        for x in (p, q):
            x.kill()
            x.wait()


if __name__ == '__main__':
    if not sys.platform.startswith('linux'):
        print('Linux only')
        sys.exit(0)
    with tempfile.TemporaryDirectory(prefix='agent-runner-test-reaper-') as d:
        for t in (test_gate, test_gate_term, test_gate_asked_again, test_pool, test_session, test_fix_session, test_keep_mark):
            t(Path(d))
    test_runner_argv()
    test_stale_headless()
    print(f'{len(FAILED)} failed' if FAILED else 'all passed')
    sys.exit(1 if FAILED else 0)
