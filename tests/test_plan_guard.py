"""B952: a ticked task is never started; a task missing from a slot worktree's plan gets the run's branch merged."""
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, report  # noqa: F401

from agent_runner import plan_guard as G


def t_ticked():
    d = Path(tempfile.mkdtemp())
    todo, done = d / 'TODO.md', d / 'DONE.md'
    todo.write_text('- [x] **B1** fixed\n- [ ] **B2** open\n', encoding='utf-8')
    done.write_text('- [x] **B3** gone\n', encoding='utf-8')
    check(G.ticked('B1', todo, done), 'a ticked task is never started')
    check(not G.ticked('B2', todo, done), 'an open task starts')
    check(G.ticked('B3', todo, done), 'a task moved to DONE.md is never started')
    check(not G.ticked('B4', todo, done), 'an unknown task is not called ticked')


def t_missing_line_merged():
    main = Path(tempfile.mkdtemp())
    git(main, 'init', '-q')
    (main / 'TODO.md').write_text('- [ ] **B1** old\n', encoding='utf-8')
    git(main, 'add', '.')
    git(main, 'commit', '-qm', 'one')
    wt = Path(tempfile.mkdtemp()) / 'wt'
    git(main, 'worktree', 'add', '-q', '-b', 'task/B2', str(wt), 'HEAD')
    (main / 'TODO.md').write_text('- [ ] **B1** old\n- [ ] **B2** added just now\n', encoding='utf-8')
    git(main, 'commit', '-qam', 'add B2')

    def merge():
        return subprocess.run(['git', 'merge', '-q', '--no-edit', 'main'], cwd=wt).returncode == 0
    check(G.ensure_line('B1', wt / 'TODO.md', lambda: False), 'a line already there needs no merge')
    check(not G.ensure_line('B2', wt / 'TODO.md', lambda: False), 'a missing line with no merge is reported')
    check(G.ensure_line('B2', wt / 'TODO.md', merge), 'a task added right before the start is found after the merge')
    check(not G.ensure_line('B9', wt / 'TODO.md', lambda: True), 'a line nowhere stays missing')
    (main / 'TODO.md').write_text('- [ ] **B1** old\n- [ ] **B2** added just now\n- [ ] **B3** not committed\n',
                                  encoding='utf-8')
    check(G.ensure_line('B3', wt / 'TODO.md', lambda: False, main / 'TODO.md'),
          'a line not yet committed in the main checkout is copied into the worktree')
    eq(G.box_of(wt / 'TODO.md', 'B3'), ' ', 'the copied line is open')
    check(G.ensure_line('B8', wt / 'TODO.md', lambda: False, main / 'TODO.md'),
          'a task in neither plan is not held back: no fresh base would bring it')


if __name__ == '__main__':
    sys.exit(report([t_ticked, t_missing_line_merged]))
