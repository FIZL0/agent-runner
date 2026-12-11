"""B967: a ticked task whose take worktree is gone and whose task/<ID> is still ahead of main gets merged."""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report, run

from agent_runner import loop as loop_m, sched as sched_m, slots as slots_m, state as state_m  # noqa: E402
from test_runner import make_repo  # noqa: E402


def test_stranded(tmp: Path):
    print('stranded: a ticked take branch with no worktree is merged and frees its files')
    repo = make_repo(tmp)
    state_m.init(repo)
    add = run(repo, 'plan', 'add', 'T', 'stranded: write s.py', '--files', 's.py')
    tid = re.search(r'\b(T\d+)\b', add.stdout + add.stderr)[1]
    add = run(repo, 'plan', 'add', 'T', 'waits on s.py', '--files', 's.py')
    other = re.search(r'\b(T\d+)\b', add.stdout + add.stderr)[1]
    eq(run(repo, 'take', tid).returncode, 0, 'taken')
    d = state_m.SLOTS_DIR / f'take-{tid}'
    (d / 's.py').write_text('# s\n', encoding='utf-8')
    eq(run(d, 'done', tid, f'{tid}: s.py').returncode, 0, '`done` commits and ticks')
    git(repo, 'worktree', 'remove', '--force', str(d))
    todo = repo / 'plan/TODO.md'
    todo.write_text(todo.read_text(encoding='utf-8').replace(f'- [ ] **{tid}**', f'- [x] **{tid}**'), encoding='utf-8')
    git(repo, 'commit', '-qam', f'plan: {tid} ticked')
    check(tid not in sched_m.open_tasks('main'), 'the task is ticked on main')
    eq(slots_m.unmerged('main', []), [tid], 'the run finds the stranded branch to merge')
    why: dict = {}
    sched_m.pick({}, set(), 'main', why=why)
    has(why.get(other, ('', ''))[1], rf'{tid} is finished but not merged', f'the dry run says what holds the files: {why}')
    r = run(repo, 'take', tid, '--merge')
    has(r.stdout, rf'{tid}: merged into main', f'--merge works with no worktree: {r.stdout}{r.stderr}')
    check(not git(repo, 'branch', '--list', f'task/{tid}') and (repo / 's.py').exists(), 'the branch is merged')
    why = {}
    sched_m.pick({}, set(), 'main', why=why)
    eq(why.get(other, ('',))[0], 'free', 'its files are free again')
    add = run(repo, 'plan', 'add', 'T', 'stranded too: write u.py', '--files', 'u.py')
    tid = re.search(r'\b(T\d+)\b', add.stdout + add.stderr)[1]
    eq(run(repo, 'take', tid).returncode, 0, 'taken')
    d = state_m.SLOTS_DIR / f'take-{tid}'
    (d / 'u.py').write_text('# u\n', encoding='utf-8')
    eq(run(d, 'done', tid, f'{tid}: u.py').returncode, 0, '`done` commits and ticks')
    git(repo, 'worktree', 'remove', '--force', str(d))
    todo.write_text(todo.read_text(encoding='utf-8').replace(f'- [ ] **{tid}**', f'- [x] **{tid}**'), encoding='utf-8')
    git(repo, 'commit', '-qam', f'plan: {tid} ticked')
    loop_m.SWEEP_AT[0] = 0.0
    merging: list = []
    loop_m.sweep_unmerged('main', merging)
    [t.join(300) for t in merging]
    check(not git(repo, 'branch', '--list', f'task/{tid}') and (repo / 'u.py').exists(), 'a running run merges it')


def main() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        tmp = Path(t)
        os.environ['CLAUDE_CONFIG_DIR'] = str(tmp)
        return report([lambda: test_stranded(tmp)])


if __name__ == '__main__':
    sys.exit(main())
