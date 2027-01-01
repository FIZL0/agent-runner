"""F935: the git fence refuses staging and commits a slot session runs in the main checkout."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import tools  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += 0 if ok else 1


with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'repo'
    slots = root / '.runner' / 'slots'
    own = slots / 'slot1'
    notes = root / '.runner' / 'notes'
    for d in (own, notes):
        d.mkdir(parents=True)

    def bash(cmd, cwd=None):
        return tools.fence('Bash', {'command': cmd}, cwd or own, own, root, slots, notes, True)

    check('git add in own worktree passes', bash('git add x.py') is None)
    check('git commit in own worktree passes', bash('git commit -m "x"') is None)
    check('cd main then git add is refused', 'main checkout' in (bash(f'cd {root} && git add x.py') or ''))
    check('git -C main commit is refused', 'main checkout' in (bash(f'git -C {root} commit -m x') or ''))
    check('git add with cwd main is refused', bash('git add x.py', cwd=root) is not None)
    check('git log in main passes', bash(f'git -C {root} log -1') is None)
    check('git status in main passes', bash('git status', cwd=root) is None)
    check('a session with no worktree is not refused',
          tools.fence('Bash', {'command': 'git add x'}, root, None, root, slots, notes, True) is None)
    check('outside the project passes', bash('cd /tmp && git add x') is None)

sys.exit(1 if fails else 0)
