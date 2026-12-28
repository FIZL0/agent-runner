"""B999c: a slot worktree's plan file is at its HEAD after a task's checkout, even when the file on disk is an
older copy git's stat cache takes for current (written in the same second, same size, as the index)."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests._check  # noqa: F401,E402  (its git config, no user identity needed)
from agent_runner import slot_prep  # noqa: E402

FAILED = []


def git(*a, cwd):
    return subprocess.run(['git', *a], cwd=str(cwd), capture_output=True, text=True)


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    ok or FAILED.append(name)


tmp = Path(tempfile.mkdtemp(prefix='b999c-'))
main = tmp / 'main'
main.mkdir()
git('init', '-q', cwd=main)
# T248: the test forces the file's mtime back with utime, but ctime cannot be set; under load the rewrite lands in
# a later second than the index's ctime and git calls it modified. Ignore ctime, so only the forced stat counts.
git('config', 'core.trustctime', 'false', cwd=main)
git('config', 'core.checkStat', 'minimal', cwd=main)
(main / 'plan').mkdir()
todo = main / 'plan' / 'TODO.md'
todo.write_text('- [ ] **B934** a task\n- [ ] **V5** rel\n')
git('add', '-A', cwd=main)
git('commit', '-qm', 'one', cwd=main)
slot = tmp / 's4'
git('worktree', 'add', '-q', '--detach', str(slot), 'main', cwd=main)
# main moves on: the plan commit (V6 replaces V5, same size)
todo.write_text('- [ ] **B934** a task\n- [ ] **V6** rel\n')
git('commit', '-qam', 'plan: V6', cwd=main)
head = git('rev-parse', 'main', cwd=main).stdout.strip()
# the slot's file becomes the new text while its index still says old; then the old text comes back with the
# index's own stat (size and mtime): git takes the stale copy for clean
st = slot / 'plan' / 'TODO.md'
info = os.stat(st)
st.write_text('- [ ] **B934** a task\n- [ ] **V5** rel\n')
os.utime(st, ns=(info.st_atime_ns, info.st_mtime_ns))
git('checkout', '-q', '-B', 'task/B934', 'main', cwd=slot)
# the race as it lands: HEAD at the plan commit; file content forced stale with the index's stat
git('update-index', '--refresh', cwd=slot)
info = os.stat(st)
st.write_text('- [ ] **B934** a task\n- [ ] **V5** rel\n')
os.utime(st, ns=(info.st_atime_ns, info.st_mtime_ns))
idx = Path(git('rev-parse', '--path-format=absolute', '--git-path', 'index', cwd=slot).stdout.strip())
later = info.st_mtime_ns + 10 * 10**9  # the index written after the file: not racy, so its stat is trusted
os.utime(idx, ns=(later, later))
check('the slot is on the plan commit', git('rev-parse', 'HEAD', cwd=slot).stdout.strip() == head)
stale = 'V6' not in st.read_text()
check('the stale copy is there and git status calls it clean (the bug)',
      stale and not git('status', '--porcelain', cwd=slot).stdout.strip())
fixed = slot_prep.at_head(slot, ['plan/TODO.md'])
check('at_head finds and restores it', fixed == ['plan/TODO.md'] and 'V6' in st.read_text())
check('a second look finds nothing', slot_prep.at_head(slot, ['plan/TODO.md']) == [])
check('a file not in HEAD is left alone', slot_prep.at_head(slot, ['plan/NONE.md']) == [])

sys.exit(1 if FAILED else 0)
