"""F911b: the waste watcher removes the build output of idle, fully pushed repair trees, and keeps busy, recent,
dirty or unpushed ones (and always the tree itself)."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import waste_repair as W  # noqa: E402
from agent_runner import build_clean  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


def git(cwd, *a):
    return subprocess.run(['git', *a], cwd=str(cwd), capture_output=True, text=True, check=True).stdout


def age(d: Path, secs: float):
    t = time.time() - secs
    gd = Path((d / '.git').read_text().split('gitdir:', 1)[1].strip())
    for p in [d, d / '.git', gd / 'HEAD', gd / 'index', gd / 'logs' / 'HEAD', gd / 'ORIG_HEAD']:
        if p.exists():
            os.utime(p, (t, t))


def build(d: Path) -> Path:
    t = d / 'target'
    t.mkdir(exist_ok=True)
    (t / 'CACHEDIR.TAG').write_bytes(build_clean.CACHEDIR_SIGNATURE + b'\n')
    (t / 'big.bin').write_bytes(b'x' * 4096)
    return t


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    repo = tmp / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.email', 't@t')
    git(repo, 'config', 'user.name', 't')
    (repo / '.gitignore').write_text('target/\n')
    git(repo, 'add', '.gitignore')
    git(repo, 'commit', '-q', '-m', 'one')
    homes = []
    for name in ('idle', 'recent', 'dirty', 'unpushed', 'busy'):
        h = tmp / 'homes' / name
        h.mkdir(parents=True)
        git(repo, 'worktree', 'add', '-q', '--detach', str(h / 'repair'), 'main')
        homes.append(h)
    tree = {h.name: h / 'repair' for h in homes}
    outs = {k: build(d) for k, d in tree.items()}
    (tree['dirty'] / 'note.txt').write_text('mine')
    (tree['unpushed'] / 'a.txt').write_text('a')
    git(tree['unpushed'], 'add', 'a.txt')
    git(tree['unpushed'], '-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-q', '-m', 'local')
    for k, d in tree.items():
        if k != 'recent':
            age(d, 2 * W.IDLE)
    proc = tmp / 'proc'
    (proc / '4242').mkdir(parents=True)
    os.symlink(str(tree['busy'].resolve()), proc / '4242' / 'cwd')

    check('repair trees found', W.repair_trees(homes) == sorted(tree.values()))
    gone = W.clean_repairs(homes, time.time(), proc=proc)
    check('idle pushed trees lose their build output', not outs['idle'].exists() and not outs['dirty'].exists()
          and sorted(g['path'] for g in gone) == sorted([str(outs['dirty']), str(outs['idle'])]))
    check('the idle tree itself stays', tree['idle'].is_dir() and (tree['idle'] / '.gitignore').exists())
    check('an uncommitted file stays', (tree['dirty'] / 'note.txt').read_text() == 'mine')
    for k in ('recent', 'unpushed', 'busy'):
        check(f'{k} tree keeps its build output', outs[k].exists())
    check('size reported', gone and gone[0]['size'] > 0)
    check('nothing more the second time', W.clean_repairs(homes, time.time(), proc=proc) == [])
    link = tmp / 'homes' / 'link'
    link.mkdir()
    os.symlink(str(tree['idle']), link / 'repair')
    check('a symlinked repair tree is not followed', W.repair_trees([link]) == [])

sys.exit(1 if fails else 0)
