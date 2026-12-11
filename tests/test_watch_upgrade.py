"""B1101: an upgrade that finds no newer version still tells when main has merged code the run is not on."""
import subprocess as sp
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_runner import watch_upgrade as wu  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


def git(root, *a):
    sp.run(['git', '-C', str(root), *a], check=True, capture_output=True)


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    git(root, 'init', '-q', '-b', 'main')
    git(root, 'config', 'user.email', 't@t')
    git(root, 'config', 'user.name', 't')
    (root / 'agent_runner').mkdir()
    (root / 'agent_runner' / 'a.py').write_text('x = 1\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'one')
    started = wu.code_tree(root)
    (root / '.git' / wu.RUN_CODE_FILE).write_text(started + '\n')  # what code_start writes for the run
    check('same code: already the latest', wu.upgrade_note('0.121.0', root) == 'already the latest (0.121.0)')
    (root / 'agent_runner' / 'a.py').write_text('x = 2\n')
    git(root, 'commit', '-qam', 'merged B1095')
    note = wu.upgrade_note('0.121.0', root)
    check('main ahead of the run: says it restarts on main', 'not on yet' in note and 'already' not in note)
    (root / '.git' / wu.RUN_CODE_FILE).unlink()
    check('no run up: already the latest', wu.upgrade_note('0.121.0', root) == 'already the latest (0.121.0)')

sys.exit(1 if fails else 0)
