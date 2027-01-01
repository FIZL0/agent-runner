#!/usr/bin/env python3
"""B1376: the fence denies Bash writes outside the slot worktree (main checkout, other slots)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner.tools import fence  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


with tempfile.TemporaryDirectory() as d:
    root = Path(d) / 'repo'
    slots = Path(d) / 'slots'
    notes = root / '.runner'
    own = slots / 'slot1'
    other = slots / 'slot2'
    for p in (root, notes, own, other):
        p.mkdir(parents=True)

    def why(cmd, cwd=own):
        return fence('Bash', {'command': cmd}, cwd, own, root, slots, notes, True)

    denied = [
        f'git -C {root} apply --index x.patch',
        f'cd {root} && git add config.py',
        f'git -C {other} checkout main',
        f'git -C {root} stash',
        f'git -C {root} restore a.py',
        f'git -C {root} commit -m x',
        f'git -C {root} cherry-pick abc',
        f'echo hi > {root}/a.py',
        f'echo hi >>{other}/a.py',
        f'cp a.py {root}/a.py',
        f'mv a.py {other}/b.py',
        f'echo x | tee {root}/a.py',
        f"sed -i 's/a/b/' {root}/a.py",
    ]
    for c in denied:
        check('denied: ' + c, why(c) is not None)
    allowed = [
        'git add a.py',
        f'git -C {own} commit -m "git -C {root} add x"',
        f'git -C {root} log',
        f'git -C {root} status',
        f'echo hi > {own}/a.py',
        f'echo hi > {notes}/asks/B1.json',
        f'cp {root}/a.py {own}/a.py',
        f'cat {root}/a.py > /tmp/x',
        'echo hi > /dev/null 2>&1',
        f"sed 's/a/b/' {root}/a.py",
        f'tee /tmp/x < {root}/a.py',
    ]
    for c in allowed:
        check('allowed: ' + c, why(c) is None)

sys.exit(1 if fails else 0)
