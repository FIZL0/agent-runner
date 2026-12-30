"""B1248a: docker/podman run from a slot gets the slot's limits and labels; Pause holds only the run's containers."""
import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import containers as K  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  got {got!r}'))
    if not ok:
        FAILS.append(name)


FAKE = r'''#!/bin/sh
echo "$@" >> "$FAKE_LOG"
if [ "$1" = ps ]; then
  case "$*" in
    *"agent-runner.run=RUN1"*"status=running"*) echo c1; echo c2;;
    *"agent-runner.run=RUN1"*) echo c1; echo c2; echo c3;;
  esac
fi
'''

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    bin_ = t / 'bin'
    bin_.mkdir()
    (bin_ / 'docker').write_text(FAKE)
    (bin_ / 'docker').chmod(0o755)
    log = t / 'log'
    path = f'{bin_}{os.pathsep}/usr/bin{os.pathsep}/bin'
    entries = K.env(3, str(t / 'shims'), 'RUN1', 4, 2 * 1024 ** 3, path=path)
    e = {**os.environ, 'FAKE_LOG': str(log), **dict(x.split('=', 1) for x in entries)}
    check('PATH starts with the shims', e['PATH'].startswith(str(t / 'shims')), e['PATH'])

    def through(*args):
        log.write_text('')
        sp.run(['docker', *args], env=e, check=True, timeout=30)
        return log.read_text().split()

    got = through('run', '--rm', 'ubuntu', 'cargo', 'test', '--workspace')
    cpus = f'--cpus={K.limits(4, None)[0]}'
    check('run gets cpus', cpus in got, got)
    check('run gets memory', f'--memory={2 * 1024 ** 3}' in got, got)
    check('run gets memory-swap equal', f'--memory-swap={2 * 1024 ** 3}' in got, got)
    check('run gets labels', 'agent-runner.run=RUN1' in got and 'agent-runner.slot=3' in got, got)
    check('image and command kept after the flags', got[-4:] == ['ubuntu', 'cargo', 'test', '--workspace'], got)

    got = through('run', '--cpus', '2', '-m', '1g', 'ubuntu', 'true')
    check('explicit cpus kept', '2' in got and not any(a.startswith('--cpus=') for a in got), got)
    check('explicit memory kept', not any(a.startswith('--memory=') for a in got) and '--memory-swap=1g' in got, got)
    got = through('-H', 'unix:///x', 'container', 'create', '--memory-swap=-1', 'img')
    check('container create too, swap kept', '--memory-swap=-1' in got and got.count('--memory-swap=-1') == 1
          and 'agent-runner.slot=3' in got, got)
    got = through('run', '--rm', '-it', '-v', '/a:/b', 'img', 'stress', '--memory', '9g', '--cpus', '8')
    check('a command\'s own --memory/--cpus does not hide the limits (F861)',
          cpus in got and f'--memory={2 * 1024 ** 3}' in got and got[-5:] == ['stress', '--memory', '9g', '--cpus', '8']
          and got.index(cpus) < got.index('img'), got)
    check('other commands untouched', through('ps', '-a') == ['ps', '-a'])

    # B1294: a process that has the shims on PATH but not their env (a test, a stop, a nested run) gets the real engine
    real_path = f'{t / "shims"}{os.pathsep}{path}'
    check('the shims are not the real engine, with no shims folder named',
          K.real('docker', path=real_path, shims='') == str(bin_ / 'docker'), K.real('docker', path=real_path, shims=''))
    lost = {k: v for k, v in e.items() if k != K.E_SHIMS}
    try:
        r = sp.run(['docker', 'ps', '-a'], env={**lost, 'FAKE_LOG': str(log)}, timeout=20, capture_output=True)
        check('a shim run without its env does not call itself', r.returncode == 0, r)
    except sp.TimeoutExpired:
        check('a shim run without its env does not call itself', False, 'it ran on for 20 s')

    # the run's side: pause, resume, stop (the run's own PATH, no shims)
    old = os.environ['PATH']
    os.environ['PATH'] = path
    os.environ['FAKE_LOG'] = str(log)
    K.STATE = str(t / 'paused.json')
    try:
        log.write_text('')
        check('pause pauses the labelled running ones', K.pause('RUN1') == ['c1', 'c2'])
        check('docker pause called', 'pause c1 c2' in log.read_text(), log.read_text())
        check('a second look pauses nothing new', K.pause('RUN1') == [])
        check('other runs untouched', K.pause('RUN2') == [])
        check('paused list kept on disk', Path(K.STATE).exists())
        K.PAUSED.clear()  # F861: a run restart forgets memory; the file brings the list back
        log.write_text('')
        check('resume unpauses only those', K.resume() == ['c1', 'c2'] and 'unpause c1 c2' in log.read_text(),
              log.read_text())
        log.write_text('')
        K.stop('RUN1', 3)
        txt = log.read_text()
        check('stop filters by slot', 'agent-runner.slot=3' in txt and 'stop -t 5 c1 c2 c3' in txt, txt)
        os.environ['PATH'] = '/nonexistent'
        check('no docker: no env, nothing paused', K.env(1, str(t / 's2'), 'R', 1, None, path='/nonexistent') == []
              and K.pause('RUN1') == [])
    finally:
        os.environ['PATH'] = old

    # B1286: shim folders on PATH (one or more, E_SHIMS unset or wrong) never resolve to a shim, never loop
    s1, s2 = str(t / 'shims'), K.shims(str(t / 'other' / 'shims'))
    multi = os.pathsep.join([s2, s1, str(bin_), '/usr/bin', '/bin'])
    old_e = os.environ.pop(K.E_SHIMS, None)
    try:
        check('real skips shims with E_SHIMS unset', K.real('docker', multi) == str(bin_ / 'docker'),
              K.real('docker', multi))
        check('real skips shims with E_SHIMS mismatched', K.real('docker', multi, '/elsewhere') == str(bin_ / 'docker'))
        check('real with only shims finds none', K.real('docker', os.pathsep.join([s2, s1])) is None)
        odd = t / 'odd'
        odd.mkdir()
        (odd / 'docker').write_text(f'#!/usr/bin/env sh\nexec python3 {K.__file__} wrap docker "$@"\n')
        (odd / 'docker').chmod(0o755)
        check('real skips a shim of another shape', K.real('docker', os.pathsep.join([str(odd), str(bin_)])) == str(bin_ / 'docker'))
        env2 = {**os.environ, 'PATH': os.pathsep.join([s2, s1])}
        env2.pop(K.E_SHIMS, None)
        r = sp.run([str(Path(s2) / 'docker'), 'ps'], env=env2, capture_output=True, text=True, timeout=20)
        check('shim with no real engine exits, no loop', r.returncode != 0, r.returncode)
        os.environ['PATH'] = multi
        os.environ['FAKE_LOG'] = str(log)
        K.PAUSED.clear()
        log.write_text('')
        check('pause with shims first on PATH reaches the real docker', K.pause('RUN1') == ['c1', 'c2'])
        check('resume with shims first on PATH', K.resume() == ['c1', 'c2'])
        log.write_text('')
        check('stop with shims first on PATH', K.stop('RUN1') == ['c1', 'c2', 'c3'], log.read_text())
    finally:
        os.environ['PATH'] = old
        if old_e is not None:
            os.environ[K.E_SHIMS] = old_e

if FAILS:
    print(f'{len(FAILS)} failed')
    sys.exit(1)
print('all passed')
