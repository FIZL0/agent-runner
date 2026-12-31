"""B1338: a question stored with `plan ask --project` from another project's chat shows under Needs you of its project.

    python3 tests/test_control_ask_stray.py
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from _check import check, eq, report  # noqa: F401 (sets the suite's own environment first)
from _ui_model import fake_run, in_tmp

from agent_runner import control_ask as A, option_tasks as O, plan as P, state as S

Q = 'agent-runner: remove the old built-in lab and point every Lab at agent-lab? [Remove it (recommended) / Leave it]'


def waits() -> dict:
    return {a[1]: a[3] for a in P.asks(S.C.todo) if a[0] == 'DECIDE'}


@in_tmp
def test_stored_from_another_project(tmp: Path) -> None:
    repo = fake_run(tmp)
    other = tmp / 'other'
    other.mkdir()
    cwd = os.getcwd()
    os.chdir(other)  # the asking chat runs in another project
    try:
        rc = O.ask_command([Q, '--project', str(repo), '--option', 'Remove it',
                            'B', 'Remove the old built-in lab everywhere', '--files', 'agent_runner/page/150-shared.js'])
    finally:
        os.chdir(cwd)
    eq(rc, 0, 'plan ask --project stores it')
    f = next(O._dir().glob('*.json'))
    eq(A.file_strays(force=True), [], 'not filed at once: the asking chat of this project may still file it')
    old = time.time() - A.STRAY_GRACE - 5
    os.utime(f, (old, old))
    ids = A.file_strays(force=True)
    eq(len(ids), 1, 'filed once the grace has passed')
    check(ids and 'built-in lab' in waits().get(ids[0], ''), 'it shows under Needs you', waits())
    eq(json.loads(f.read_text()).get('item'), ids[0] if ids else None, 'its stored tasks know the item')
    eq(O.stored(Q, item=ids[0]).get('Remove it', [[]])[0][:1], ['B'], 'a tap on the option finds its tasks')
    os.utime(f, (old, old))
    eq(A.file_strays(force=True), [], 'not filed twice')
    eq(S.git('status', '--porcelain', '--', S.plan_rel('TODO.md')).stdout.strip(), '', 'the plan is committed')


@in_tmp
def test_waiting_already(tmp: Path) -> None:
    fake_run(tmp)
    tid = P.add('F', 'Control session 2 asked the person', todo=S.C.todo)
    P.block(tid, f'DECIDE: {Q}', todo=S.C.todo, after=[])
    p = O.store(Q, {'Remove it': [['B', 'x', '--files', 'a']]}, 'q')
    old = time.time() - A.STRAY_GRACE - 5
    os.utime(p, (old, old))
    eq(A.strays(), [], 'a question a chat already filed is not filed again')


if __name__ == '__main__':
    raise SystemExit(report([test_stored_from_another_project, test_waiting_already]))
