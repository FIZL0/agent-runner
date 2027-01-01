#!/usr/bin/env python3
"""B1370: a draft of a task's own work staged in the main checkout is saved, cleared, and the merge goes on;
a real unrelated edit still holds it."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, git, report  # noqa: E402
from agent_runner import sched as m_sched, state as m_state  # noqa: E402

BODY = ''.join(f'line {i} = {i * 7}\n' for i in range(40))


def make(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n- [ ] **W1** work | files: cfg.py\n', encoding='utf-8')
    (repo / 'cfg.py').write_text(BODY, encoding='utf-8')
    (repo / 'other.py').write_text('# other\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nremote = false\nmin_free_gb = 0\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    git(repo, 'checkout', '-q', '-b', 'task/W1')
    (repo / 'cfg.py').write_text(BODY.replace('line 3 = 21', 'line 3 = hook()') + 'from cfg_hook import hook\n',
                                 encoding='utf-8')
    (repo / 'cfg_hook.py').write_text('def hook():\n    return 21\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'W1: split')
    git(repo, 'checkout', '-q', 'main')
    return repo


def test_draft_cleared(tmp: Path):
    print('stale main: a staged draft of the task\'s own files is saved, cleared, and the merge may go on')
    repo = make(tmp / 'a')
    m_state.init(repo)
    (repo / 'cfg.py').write_text(BODY.replace('line 3 = 21', 'line 3 = hook( )') + 'from cfg_hook import hook\n',
                                 encoding='utf-8')
    (repo / 'cfg_hook.py').write_text('def hook():\n    return 20\n', encoding='utf-8')
    git(repo, 'add', '-A')
    check(not m_sched.blocked_by_edits('W1', 'main'), 'the draft does not hold the merge')
    patch = repo / '.runner' / 'W1-stale-staged.patch'
    check(patch.is_file() and 'cfg_hook.py' in patch.read_text(), 'the draft is saved as a patch')
    eq(git(repo, 'status', '--porcelain'), '', 'and the main checkout is clean')
    check('stale-staged' in (repo / '.runner/run.log').read_text(), 'and the log says so')
    eq(git(repo, 'merge', '-q', 'task/W1'), '', 'the merge lands')


def test_human_edit_holds(tmp: Path):
    print('stale main: a real unrelated edit still holds the merge')
    repo = make(tmp / 'b')
    m_state.init(repo)
    (repo / 'other.py').write_text('# somebody\'s own work\n', encoding='utf-8')
    git(repo, 'add', 'other.py')
    check(m_sched.blocked_by_edits('W1', 'main'), 'a staged edit outside the branch holds it')
    eq((repo / 'other.py').read_text(), '# somebody\'s own work\n', 'and is left alone')
    git(repo, 'reset', '-q')
    (repo / 'cfg.py').write_text('# rewritten by hand\n', encoding='utf-8')
    check(m_sched.blocked_by_edits('W1', 'main'), 'an edit far from the branch\'s version of its file holds it')
    eq((repo / 'cfg.py').read_text(), '# rewritten by hand\n', 'and is left alone')
    check(not (repo / '.runner' / 'W1-stale-staged.patch').exists(), 'no patch is written')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'a').mkdir()
    (tmp / 'b').mkdir()
    return report([lambda: test_draft_cleared(tmp), lambda: test_human_edit_holds(tmp)])


if __name__ == '__main__':
    sys.exit(main())
