"""F908: the waste watcher ends what no run or session needs, and never what it must not. Real detached
processes: this test makes itself their subreaper and counts as their init."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import reaper, waste  # noqa: E402

FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


if not sys.platform.startswith('linux') or not reaper.adopt():
    print('skipped: needs Linux and a child subreaper')
    sys.exit(0)

ME = os.getpid()
waste.is_init = lambda proc, p: p == ME  # what this test leaves is handed to it, as to init
TMP = Path(tempfile.mkdtemp(prefix='waste-'))
SLEEP = 'import time; time.sleep(120)'
started = []


def orphan(argv, cwd=None, env=None):
    """Start `argv` detached: its starter ends at once, so its parent is this process (its 'init')."""
    # without AGENT_RUNNER: the run's own watch (watch_temp.end_orphans) would end a dead session's at once
    e = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_CODE_SESSION_ID', reaper.KEEP_ENV, 'AGENT_RUNNER')}
    e.update(env or {})
    p = subprocess.Popen([sys.executable, '-c', 'import subprocess,sys; print(subprocess.Popen(sys.argv[1:], '
                          'stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)', *argv],
                         cwd=cwd or TMP, env=e, stdout=subprocess.PIPE, text=True)
    pid = int(p.communicate()[0])
    started.append(pid)
    deadline = time.time() + 5
    while time.time() < deadline and waste.table(Path('/proc')).get(pid, {}).get('parent') != ME:
        time.sleep(0.05)
    return pid


def alive(pid):
    try:
        os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        pass
    return Path(f'/proc/{pid}').exists() and waste._state(pid) not in 'ZX'


def by_pid(found):
    return {f['pid']: f for f in found}


try:
    test_dir = TMP / 'agent-runner-test-abc' / 'proj'
    test_dir.mkdir(parents=True)
    gate = TMP / 'gates' / 'gate1'
    gate.mkdir(parents=True)
    live_gate = TMP / 'gates' / 'gate2'
    live_gate.mkdir(parents=True)
    prof = TMP / 'prof'
    prof.mkdir()
    bindir = TMP / 'bin'
    bindir.mkdir()
    shutil.copy(sys.executable, bindir / 'tmux')
    checkout = TMP / 'checkout'
    checkout.mkdir()
    (checkout / 'run').write_text('#!/bin/sh\nexec ' + sys.executable + ' -c "import time; time.sleep(120)"\n')
    (checkout / 'run').chmod(0o755)

    test = orphan([sys.executable, '-c', SLEEP], cwd=test_dir)
    gated = orphan([sys.executable, '-c', SLEEP, str(gate / 'x')])
    prof2 = TMP / 'prof-xa36OD'
    prof2.mkdir()
    # Chromium rewrites its command line as one string, spaces for NULs
    chromium = orphan(['bash', '-c', f'exec -a "chrome --headless --user-data-dir={prof2} --no-first-run" {sys.executable} -c "{SLEEP}"'])
    browser = orphan([sys.executable, '-c', SLEEP, '--headless', f'--user-data-dir={prof}'])
    session = orphan([sys.executable, '-c', SLEEP], env={'CLAUDE_CODE_SESSION_ID': 'dead-1'})
    # the nevers
    shim = orphan([sys.executable, '-c', SLEEP, '-m', 'agent_runner', 'run', '--slot-shim'], env={'CLAUDE_CODE_SESSION_ID': 'live-1'})
    agent_lives = orphan([sys.executable, '-c', SLEEP], env={'CLAUDE_CODE_SESSION_ID': 'live-1'})
    a_run = orphan([sys.executable, '-c', SLEEP, str(checkout / 'agent-runner'), 'run'], env={'CLAUDE_CODE_SESSION_ID': 'dead-2'})
    home = orphan([sys.executable, '-c', SLEEP, str(checkout / 'agent-runner'), 'home'], env={'CLAUDE_CODE_SESSION_ID': 'dead-2'})
    page_only = orphan([sys.executable, '-c', SLEEP, str(checkout / 'run'), 'page-only', '--handed'], env={'CLAUDE_CODE_SESSION_ID': 'dead-2'})
    gate_page = orphan([sys.executable, '-c', SLEEP, str(gate / 'run'), 'page-only', '--handed'])
    persons = orphan([sys.executable, '-c', SLEEP], env={'CLAUDE_CODE_SESSION_ID': 'dead-3', reaper.KEEP_ENV: '1'})
    tmux = orphan([str(bindir / 'tmux'), '-c', SLEEP], env={'CLAUDE_CODE_SESSION_ID': 'dead-4'})
    of_live_gate = orphan([sys.executable, '-c', SLEEP], cwd=live_gate)
    starter = subprocess.Popen([sys.executable, '-c', 'import subprocess,sys; subprocess.run([sys.executable, "-c", sys.argv[1]])', SLEEP],
                               cwd=live_gate, stdout=subprocess.DEVNULL, start_new_session=True)  # the live gate's own: its starter (here) lives
    person_plain = orphan([sys.executable, '-c', SLEEP])  # nothing says agent-runner

    found = by_pid(waste.look(live={'live-1'}, full=True))
    check('a test-folder leftover is to end', found.get(test, {}).get('act') == 'end?')
    check('a gate-folder leftover is to end', found.get(gated, {}).get('act') == 'end?')
    check('a headless browser on a temp profile is to end', found.get(browser, {}).get('act') == 'end?'
          and found[browser]['kind'] == 'browser')
    check('a browser with a rewritten command line names its profile', found.get(chromium, {}).get('profile') == str(prof2)
          or print(found.get(chromium)))
    check('a dead session\'s leftover is to end', found.get(session, {}).get('act') == 'end?')
    check('a page-only from a gate folder is to end', found.get(gate_page, {}).get('act') == 'end?')
    check('a shim whose agent lives is kept', not found.get(shim, {}).get('act', 'keep').startswith('end'))
    check('a process of a live agent is kept', not found.get(agent_lives, {}).get('act', 'keep').startswith('end'))
    check('a run is kept', not found.get(a_run, {}).get('act', 'keep').startswith('end'))
    check('Home is kept', not found.get(home, {}).get('act', 'keep').startswith('end'))
    check('a page-only of a real checkout is kept', not found.get(page_only, {}).get('act', 'keep').startswith('end'))
    check('the person\'s is not even listed', persons not in found)
    check('tmux is kept', not found.get(tmux, {}).get('act', 'keep').startswith('end'))
    check('a live gate\'s is not listed', of_live_gate not in found)
    check('what names no agent-runner thing is not listed', person_plain not in found)
    some = found[test]
    check('a finding has id, kind, what, size, since, act',
          all(k in some for k in ('id', 'kind', 'what', 'size', 'since', 'act')) and some['size'] > 0)
    doubt = by_pid(waste.look(live=set(), full=False)).get(session, {})
    check('in doubt it is reported', doubt.get('act') == 'report: in doubt' or print(doubt))

    # systemd services and containers, by their cgroup
    fake = TMP / 'proc' / '7'
    fake.mkdir(parents=True)
    (fake / 'comm').write_text('x\n')
    (fake / 'cgroup').write_text('0::/user.slice/user@1000.service/app.slice/foo.service\n')
    check('a systemd service is never ended', waste.guarded(TMP / 'proc', 7, 'x', True) == 'a systemd service')
    (fake / 'cgroup').write_text('0::/system.slice/docker-abc.scope\n')
    check('a container is never ended', waste.guarded(TMP / 'proc', 7, 'x', True) == 'a container')

    # the watcher: two looks 10 min apart, the same start time
    store = TMP / 'home'
    w = waste.Watcher(store, mode_fn=lambda: 'end', look_fn=lambda: waste.look(live={'live-1'}, full=True), grace=1.0)
    t0 = 1000.0
    check('the first look ends nothing', w.tick(t0) == [] and alive(test))
    check('a look 5 min on ends nothing', w.tick(t0 + 300) == [] and alive(test))
    w.mode_fn = lambda: 'report'
    check('report mode ends nothing', w.tick(t0 + 700) == [] and alive(test))
    w.mode_fn = lambda: 'end'
    ended = {f['pid'] for f in w.tick(t0 + 700)}
    check('ten minutes on, each kind is ended', {test, gated, browser, chromium, session, gate_page} <= ended or print(ended, test, gated, browser, session, gate_page))
    time.sleep(0.2)
    check('the ended are gone', not any(alive(p) for p in (test, gated, browser, session, gate_page)))
    nevers = (shim, agent_lives, a_run, home, page_only, persons, tmux, of_live_gate)
    check('the nevers live on', all(alive(p) for p in nevers) or print([alive(p) for p in nevers]))
    check('the temp profile folder is gone', not prof.exists())
    check('the rewritten browser\'s profile is gone too', not prof2.exists())
    lines = (store / waste.LOG).read_text().splitlines()
    check('each ending is one line in waste.jsonl', len(lines) == len(ended))
    check('the last day\'s endings are read back', len(waste.endings(store, 0)) == len(ended))
    off = waste.Watcher(store, mode_fn=lambda: 'off', look_fn=lambda: 1 / 0)
    check('off looks at nothing', off.tick() == [])
    # F928: look_disk runs waste_logs: an ended session's big log goes, a slot's big log is a Clean choice
    from agent_runner import waste_disk, waste_gates, waste_repair
    saved = (waste_disk.clean_scratch, waste_gates.clean_gates, waste_repair.clean_repairs, waste_disk.temp_roots,
             waste.waste_logs_homes)
    lh = TMP / 'run-home'
    lh.mkdir()
    old = lh / '12345678-1234-1234-1234-123456789abc.log'
    old.write_bytes(b'x' * (6 * 2 ** 20))
    old.with_suffix('.exit').write_text('0')
    os.utime(old, (time.time() - 2 * 86400,) * 2)
    slot = lh / 'slot-1.log'
    slot.write_bytes(b'x' * (6 * 2 ** 20))
    try:
        waste_disk.clean_scratch = waste_gates.clean_gates = waste_repair.clean_repairs = lambda *a, **k: []
        waste_disk.temp_roots = lambda: [TMP / 'no-temp']
        waste.waste_logs_homes = lambda: [lh]
        w = waste.Watcher(store, mode_fn=lambda: 'end', look_fn=lambda: [])
        got = w.look_disk(time.time(), 'end')
        check('look_disk removes the ended session\'s big log', not old.exists() and [g['kind'] for g in got] == ['log'])
        check('the slot\'s big log stays', slot.exists())
        check('the slot\'s big log is a Clean choice with its size',
              [(c['path'], c['size']) for c in w.choices] == [(str(slot), 6 * 2 ** 20)])
        check('clean_choices lists it too', [c['path'] for c in waste.clean_choices()] == [str(slot)])
        check('report mode removes nothing', waste.Watcher(store).look_disk(time.time() + 1e5, 'report') == [])
        check('the removal is written down', any(old.name in line for line in (store / waste.LOG).read_text().splitlines()))
    finally:
        (waste_disk.clean_scratch, waste_gates.clean_gates, waste_repair.clean_repairs, waste_disk.temp_roots,
         waste.waste_logs_homes) = saved
    os.killpg(starter.pid, 9)
    starter.wait()
finally:
    for p in started:
        try:
            os.kill(p, 9)
        except OSError:
            pass
    time.sleep(0.2)
    for p in started:
        try:
            os.waitpid(p, os.WNOHANG)
        except ChildProcessError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print('FAILED' if FAILS else 'all passed')
sys.exit(1 if FAILS else 0)
