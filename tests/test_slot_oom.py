"""F810: a slot whose session is a memory hog under a small cap is killed alone (the run goes on), resumes once,
and is blocked after its second kill, with the peak in the reason."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, report, git
from agent_runner import plat, slot_oom, state as S

HOG = [sys.executable, '-c', 'b = []\nwhile True: b.append(bytearray(16 << 20))']


def hog_once(n: int) -> None:
    argv = slot_oom.scoped(n, HOG)
    check(argv[0] == 'systemd-run' and argv[-len(HOG):] == HOG, 'the session starts in its own scope', argv[:3])
    r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    check(r.returncode != 0, 'the hog is killed, this process goes on', r.returncode)


def test_oom() -> None:
    if not plat.slot_scope('agent-runner-probe', 1 << 26):
        print('no systemd user scopes here: only the decisions are checked')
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
        if plat.slot_scope('agent-runner-probe', 1 << 26):
            hog_once(1)
            first = slot_oom.ended(1, 'F1')
            check(first and first[0] == 'resume' and 'killed for memory (peak' in first[1], 'first kill resumes', first)
            check(slot_oom.ended(1, 'F1') is None, 'read once')
            hog_once(1)
            second = slot_oom.ended(1, 'F1')
            check(second and second[0] == 'block', 'second kill blocks', second)
        else:
            slot_oom.unit_file(1).write_text('x', encoding='utf-8')
            real = plat.scope_result
            plat.scope_result = lambda u: {'Result': 'oom-kill', 'MemoryPeak': str(100 << 20)}
            try:
                check(slot_oom.ended(1, 'F1') == ('resume', 'killed for memory (peak 100 MB)'), 'first resumes')
                slot_oom.unit_file(1).write_text('x', encoding='utf-8')
                second = slot_oom.ended(1, 'F1')
                check(second and second[0] == 'block', 'second blocks')
            finally:
                plat.scope_result = real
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


report([test_oom])
