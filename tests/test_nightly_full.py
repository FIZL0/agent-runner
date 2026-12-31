"""F907: a red nightly run files one B task naming the bad merge; a green run files nothing."""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent_runner import nightly_full as nf  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


def git(root, *a):
    return subprocess.run(['git', '-C', root, *a], capture_output=True, text=True, check=True).stdout.strip()


def commit(root, content, msg):
    with open(os.path.join(root, 'state'), 'w') as f:
        f.write(content)
    git(root, 'add', 'state')
    git(root, 'commit', '-q', '--allow-empty', '-m', msg)
    return git(root, 'rev-parse', 'HEAD')


root = tempfile.mkdtemp()
git(root, 'init', '-q', '-b', 'main')
git(root, 'config', 'user.email', 't@t')
git(root, 'config', 'user.name', 't')
commit(root, 'ok', 'base')


def passes(sha):
    return git(root, 'show', f'{sha}:state') == 'ok'


filed = []
r = nf.nightly(root, 'true', passes=passes, file_task=lambda t: filed.append(t) or 'B1', day='d1')
check('green run files nothing', r == 'green' and not filed)
check('a second run the same night does nothing', nf.nightly(root, 'true', passes=passes, file_task=filed.append, day='d1') is None)

commit(root, 'ok', 'merge one')
bad = commit(root, 'broken', 'merge two breaks it')
commit(root, 'broken', 'merge three')
commit(root, 'broken', 'merge four')
r = nf.nightly(root, 'true', passes=passes, file_task=lambda t: filed.append(t) or 'B1', day='d2')
check('red run files one task', r == 'B1' and len(filed) == 1)
check('it names the bad merge', filed and bad[:12] in filed[0] and 'merge two breaks it' in filed[0])
check('bisect on a plain list', nf.bisect(['a', 'b', 'c', 'd', 'e'], lambda c: c < 'd') == 'd')

commit(root, 'ok', 'fix')
r = nf.nightly(root, 'true', passes=passes, file_task=filed.append, day='d3')
check('green again files nothing more', r == 'green' and len(filed) == 1)

sys.exit(1 if fails else 0)
