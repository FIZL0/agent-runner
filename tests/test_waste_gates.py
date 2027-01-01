"""F911a: the waste watcher removes gate trees unused for the gate age limit, and keeps recent, busy or dirty ones."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import waste_gates as W  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


def git(cwd, *a):
    return subprocess.run(['git', *a], cwd=str(cwd), capture_output=True, text=True, check=True).stdout


def age(d: Path, secs: float):
    """Make gate tree d look last used `secs` ago (its folder and git record)."""
    t = time.time() - secs
    gd = Path((d / '.git').read_text().split('gitdir:', 1)[1].strip())
    for p in [d, d / '.git', gd / 'HEAD', gd / 'index', gd / 'logs' / 'HEAD', gd / 'ORIG_HEAD']:
        if p.exists():
            os.utime(p, (t, t))


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    repo = tmp / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / '.gitignore').write_text('target/\n')
    git(repo, 'add', '.gitignore')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'one')
    root = tmp / 'gates'
    names = ['gate1', 'gate2', 'gate3', 'gate4', 'gate5']
    for n in names:
        git(repo, 'worktree', 'add', '-q', '--detach', str(root / n))
    (root / 'gate1' / 'target').mkdir()
    (root / 'gate1' / 'target' / 'big').write_bytes(b'x' * 1000)
    (root / 'gate3' / 'new.txt').write_text('uncommitted')  # dirty
    git(root / 'gate5', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'local')
    for n in ['gate1', 'gate3', 'gate4', 'gate5']:
        age(root / n, 8 * 86400)
    age(root / 'gate2', 2 * 86400)  # recent
    busy = [str((root / 'gate4').resolve() / 'sub')]  # a process works in gate4

    check('last_used reads the git record', abs(W.last_used(root / 'gate1') - (time.time() - 8 * 86400)) < 5)
    check('dirty kept', W.kept_work(root / 'gate3') == 'uncommitted changes')
    check('unpushed kept', 'unpushed' in W.kept_work(root / 'gate5'))
    check('clean has no kept work', W.kept_work(root / 'gate1') == '')
    # F929: a detached test-merge of two refs is not kept; a merge with an unpushed parent is
    gm = tmp / 'gm'
    git(repo, 'worktree', 'add', '-q', '-b', 'task/x', str(gm))
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'task')
    git(gm, 'checkout', '-q', '--detach', 'main')
    git(gm, 'branch', 'task/y')
    git(gm, 'checkout', '-q', 'task/y')
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'y')
    git(gm, 'checkout', '-q', '--detach', 'main')
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'merge', '-q', '--no-ff', '-m', 'test merge', 'task/x')
    check('test-merge of pushed parents not kept', W.kept_work(gm) == '')
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'merge', '-q', '--no-ff', '-m', 'queued', 'task/y')
    check('stacked queued merges not kept', W.kept_work(gm) == '')
    git(gm, 'checkout', '-q', '--detach', 'main')
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'lost')
    git(gm, '-c', 'user.name=t', '-c', 'user.email=t@t', 'merge', '-q', '--no-ff', '-m', 'm2', 'task/x')
    check('merge with unpushed parent kept', 'unpushed' in W.kept_work(gm))
    old = [d.name for d in W.old_gates([root], time.time(), busy)]
    check('only the old idle clean gate is picked', old == ['gate1'])

    proc = tmp / 'proc'  # a made-up /proc: one process working in gate4
    (proc / '42' / 'fd').mkdir(parents=True)
    os.symlink(str((root / 'gate4').resolve()), proc / '42' / 'cwd')
    gone = W.clean_gates([root], time.time(), proc=proc)
    check('gate1 removed', [g['path'] for g in gone] == [str(root / 'gate1')] and not (root / 'gate1').exists())
    check('size reported', gone and gone[0]['size'] >= 1000)
    check('recent, dirty, busy, unpushed kept', all((root / n).exists() for n in ['gate2', 'gate3', 'gate4', 'gate5']))
    check('worktree record pruned', str(root / 'gate1') not in git(repo, 'worktree', 'list'))
    # the pool makes it again when a gate needs it
    from agent_runner import gate_pool
    gate_pool.ensure_worktree(repo, root / 'gate1')
    check('gate tree made again', (root / 'gate1' / '.git').exists())

print('FAILED' if fails else 'all ok')
sys.exit(1 if fails else 0)
