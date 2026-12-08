"""B1038: a worktree whose plan predates the task still gets the task's brief, from the main checkout's plan."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from _check import check, has, report
from agent_runner import brief as BR, state as S


def git(cwd: Path, *a: str) -> None:
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=str(cwd), check=True,
                   capture_output=True)


def test_worktree_plan_lacks_task() -> None:
    with tempfile.TemporaryDirectory() as d:
        main = Path(d).resolve() / 'main'
        main.mkdir()
        git(main, 'init', '-q', '-b', 'main')
        (main / 'plan').mkdir()
        (main / 'plan' / 'TODO.md').write_text('# TODO\n', encoding='utf-8')
        git(main, 'add', '-A')
        git(main, 'commit', '-q', '-m', 'init')
        wt = Path(d).resolve() / 's3'
        git(main, 'worktree', 'add', '-q', str(wt), '-b', 'task/F9')
        (main / 'plan' / 'TODO.md').write_text('# TODO\n- [ ] **F9** make the thing\n', encoding='utf-8')
        for root in (main, wt):  # the runner's config, and one loaded inside the worktree
            S.init(root)
            got = BR.brief_for('F9', wt)
            check('produced nothing' not in got, f'brief found from {root.name}', got[:200])
            has(got, 'make the thing', 'the task line from the main plan')
        run = Path(__file__).resolve().parent.parent / 'run'
        r = subprocess.run([str(run), 'plan', 'brief', 'F9'], cwd=str(wt), capture_output=True, text=True)
        has(r.stdout + r.stderr, 'make the thing', '`run plan brief` inside the worktree reads the main plan')
        missing = BR.brief_for('F404', wt)
        check(BR.brief_missing(missing, 'F404'), 'F701: a task with no plan line anywhere reads as a missing brief')
        check(not BR.brief_missing(got, 'F9'), 'F701: a found brief is not missing')


if __name__ == '__main__':
    raise SystemExit(report([test_worktree_plan_lacks_task]))
