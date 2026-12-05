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


def t_dropped_restored():
    """B999b: a branch whose TODO.md lacks a task main had keeps it after the merge."""
    r = Path(tempfile.mkdtemp())
    git(r, 'init', '-q', '-b', 'main')
    (r / 'TODO.md').write_text('- [ ] **B1** one\n- [ ] **B2** two\n  - its note\n\n## Later\n\nx\n', encoding='utf-8')
    git(r, 'add', '.')
    git(r, 'commit', '-qm', 'one')
    git(r, 'checkout', '-qb', 'task/B1')
    (r / 'TODO.md').write_text('- [x] **B1** one\n\n## Later\n\nx\n', encoding='utf-8')  # the branch lost B2
    git(r, 'commit', '-qam', 'B1 done')
    git(r, 'checkout', '-q', 'main')
    (r / 'TODO.md').write_text('- [ ] **B1** one\n- [ ] **B2** two\n  - its note\n\n## Later\n\nx\n- [ ] **B3** added on main\n  - a note\n',
                               encoding='utf-8')
    git(r, 'commit', '-qam', 'add B3')
    (r / 'DONE.md').write_text('', encoding='utf-8')
    base = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=r, capture_output=True, text=True).stdout.strip()
    subprocess.run(['git', 'merge', '-q', '--no-commit', 'task/B1'], cwd=r, capture_output=True)
    git(r, 'checkout', 'task/B1', '--', 'TODO.md')  # a fix session took the branch's plan whole
    git(r, 'commit', '-qm', 'Merge: B1 done')
    eq(G.box_of(r / 'TODO.md', 'B2'), None, 'git\'s own merge drops B2 (the bug as reported)')
    eq(G.box_of(r / 'TODO.md', 'B3'), None, 'the branch\'s plan taken whole drops B3, added on main')
    got = G.restore_dropped(r, base, 'TODO.md', 'DONE.md')
    for t in ('B1', 'B2', 'B3'):
        check(G.box_of(r / 'TODO.md', t) is not None, f'{t} is in TODO.md after the merge')
    eq(sorted(got), ['B2', 'B3'], 'both dropped tasks are restored')
    text = (r / 'TODO.md').read_text(encoding='utf-8')
    check('  - a note' in text and '  - its note' in text, 'their notes come too')
    eq(G.restore_dropped(r, base, 'TODO.md', 'DONE.md'), [], 'nothing restored twice')


if __name__ == '__main__':
    sys.exit(report([t_ticked, t_missing_line_merged, t_dropped_restored]))
