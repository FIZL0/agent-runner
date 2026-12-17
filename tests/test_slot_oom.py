"""F810: a slot whose session is a memory hog under a small cap is killed alone (the run goes on), resumes once,
and is blocked after its second kill, with the peak in the reason.

T158: by default the kernel's kill is SIMULATED (scope argv built without starting it, scope results faked), so the
gate never makes a real OOM kill (and no desktop OOM notification). Tradeoff: the default run does not prove that
systemd really kills the hog and reports Result=oom-kill. That real-kernel coverage is opt-in:

    AGENT_RUNNER_REAL_OOM=1 python3 tests/test_slot_oom.py   (and tests/test_plat.py)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, report, git
from agent_runner import plat, slot_oom, state as S

import os
REAL_OOM = os.environ.get('AGENT_RUNNER_REAL_OOM') == '1'
SKIP_REAL = 'SKIP real OOM kill (simulated instead; set AGENT_RUNNER_REAL_OOM=1 to run it for real)'

HOG = [sys.executable, '-c', 'b = []\nwhile True: b.append(bytearray(16 << 20))']


def hog_once(n: int) -> None:
    argv = slot_oom.scoped(n, HOG)
    check(argv[0] == 'systemd-run' and argv[-len(HOG):] == HOG, 'the session starts in its own scope', argv[:3])
    r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    check(r.returncode != 0, 'the hog is killed, this process goes on', r.returncode)


def test_oom() -> None:
    real = REAL_OOM and bool(plat.slot_scope('agent-runner-probe', 1 << 26))
    if not real:
        print(SKIP_REAL if not REAL_OOM else 'no systemd user scopes here: only the decisions are checked')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        git(tmp, 'init', '-q')
        (tmp / 'plan').mkdir()
        (tmp / 'plan' / 'TODO.md').write_text('# TODO\n\n- [ ] **F1** a task that eats memory\n', encoding='utf-8')
        git(tmp, 'add', '-A')
        git(tmp, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'plan')
        S.init(tmp)
        total = plat.slot_memory_max(1.0)
        S.C.run['slot_memory_share'] = (96 << 20) / total  # a 96 MB cap
        if real:
            hog_once(1)
            first = slot_oom.ended(1, 'F1')
            check(first and first[0] == 'resume' and 'killed for memory (peak' in first[1], 'first kill resumes', first)
            check(slot_oom.ended(1, 'F1') is None, 'read once')
            hog_once(1)
            second = slot_oom.ended(1, 'F1')
            check(second and second[0] == 'block', 'second kill blocks', second)
        else:
            # Simulated: scoped() builds the real scope argv (no probe, nothing started); the kill is faked.
            real_scope, real_result = plat.slot_scope, plat.scope_result
            results = {}
            plat.slot_scope = lambda unit, cap=None, probe=True: real_scope(unit, cap, probe=False)
            plat.scope_result = lambda u: results.get(u, {})
            try:
                argv = slot_oom.scoped(1, HOG)
                check(argv[0] == 'systemd-run' and argv[-len(HOG):] == HOG and any(a.startswith('MemoryMax=') for a in argv), 'the session gets a capped scope', argv)
                unit = slot_oom.unit_file(1).read_text(encoding='utf-8')
                results[unit] = {'Result': 'success', 'MemoryPeak': str(10 << 20)}
                check(slot_oom.ended(1, 'F1') is None, 'a scope that ended well: no kill')
                slot_oom.scoped(1, HOG)
                unit = slot_oom.unit_file(1).read_text(encoding='utf-8')
                results[unit] = {'Result': 'oom-kill', 'MemoryPeak': str(100 << 20)}
                first = slot_oom.ended(1, 'F1')
                check(first == ('resume', 'killed for memory (peak 100 MB)'), 'first kill resumes, with the peak', first)
                check(slot_oom.ended(1, 'F1') is None, 'read once')
                slot_oom.scoped(1, HOG)
                unit = slot_oom.unit_file(1).read_text(encoding='utf-8')
                results[unit] = {'Result': 'oom-kill', 'MemoryPeak': str(120 << 20)}
                second = slot_oom.ended(1, 'F1')
                check(second == ('block', 'killed for memory (peak 120 MB)'), 'second kill blocks', second)
            finally:
                plat.slot_scope, plat.scope_result = real_scope, real_result
        ok_scope = slot_oom.scoped(2, ['true'])
        S.C.run['slot_memory_share'] = 0
        check(slot_oom.scoped(2, ['true']) == ['true'], 'share 0: no scope', ok_scope)
        import os
        os.environ.setdefault('GIT_AUTHOR_NAME', 't'); os.environ.setdefault('GIT_AUTHOR_EMAIL', 't@t')
        os.environ.setdefault('GIT_COMMITTER_NAME', 't'); os.environ.setdefault('GIT_COMMITTER_EMAIL', 't@t')
        check(slot_oom.block('F1', second[1], ''), 'blocked and committed')
        todo = (tmp / 'plan' / 'TODO.md').read_text(encoding='utf-8')
        check('[~] **F1**' in todo and 'killed for memory' in todo and 'MB' in todo, 'the reason has the peak', todo)
        check(not slot_oom.count_file('F1').exists(), 'the count starts over once blocked')


def test_run_loop() -> None:
    """T152: a whole `run once` whose real agent session (the harness loop, on a fake provider) runs a memory hog
    under a 300 MB slot cap: killed for memory, it resumes in its slot, and its second kill blocks the task."""
    import json
    import os
    import shutil
    if not REAL_OOM:
        print('SKIP whole run: ' + SKIP_REAL)
        return
    if not shutil.which('node') or not plat.slot_scope('agent-runner-probe', 1 << 26):
        print('SKIP whole run: needs node and systemd user scopes')
        return
    import test_no_claude as NC
    from agent_runner.config import runner_cmd
    tmp = Path(tempfile.mkdtemp(prefix='slot-oom-run-')).resolve()
    # One write past the cap at once.
    hog = f'{sys.executable} -c "b = b\'x\' * (600 << 20)"'
    total = plat.slot_memory_max(1.0)
    root = NC.repo_at(tmp / 'repo', run=f'slot_memory_share = {(300 << 20) / total!r}\n')
    NC.logged_in(tmp)
    step = [['bash', {'command': hog}]]
    (tmp / 'script.json').write_text(json.dumps({'task': [step] * 6}), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k != 'AGENT_RUNNER_CONFIG'}
    try:
        p = subprocess.run([*runner_cmd(), 'run', 'once', '--pause', '1'], cwd=root, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=600)
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        out = f'timed out: {(e.stdout or b"")[-3000:]!r}'
    log = (root / '.runner' / 'run.log').read_text(encoding='utf-8', errors='replace')
    kinds = [c['kind'] for c in NC.calls(tmp)]
    check(kinds.count('task') >= 2, 'the session ran, and ran again after its kill', (kinds, out[-2000:]))
    check(log.count('killed for memory (peak') >= 2, 'the run log says killed for memory, with the peak', log[-3000:])
    check('resumes in this slot' in log, 'the first kill resumes in its slot', log[-3000:])
    check('F1 blocked: killed for memory' in log, 'the second kill blocks the task', log[-3000:])
    todo = (root / 'plan' / 'TODO.md').read_text(encoding='utf-8')
    check('[~] **F1**' in todo and 'killed for memory' in todo, 'the plan says why', todo)
    shutil.rmtree(tmp, ignore_errors=True)


report([test_oom, test_run_loop])
