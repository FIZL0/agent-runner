"""F731b: long-lived branches (agent_runner/branch_queue.py)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import branch_queue as L  # noqa: E402

fails = 0


def eq(got, want, what):
    global fails
    ok = got == want
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else f'\n         got {got!r}\n         want {want!r}'))
    fails += not ok


eq(L.branch_ref('beta'), 'lane/beta', 'a branch is a lane/ branch')
eq((L.valid('beta-2'), L.valid('Beta'), L.valid('-x'), L.valid('a..b'), L.valid('')), (True, False, False, False, False),
   'branch names are checked')
eq((L.name_of('lane/beta'), L.name_of('task/F1'), L.name_of('main')), ('beta', '', ''), 'name_of reads long-lived branches only')

plan = ['- [ ] **F1** main work | files: a.py',
        '- [ ] **F2** beta work | files: b.py | lane: beta',
        '- [x] **F3** done beta | lane: beta',
        '- [ ] **F4** more beta | lane: `beta` | after: F2',
        '- [ ] **B5** gamma | lane: gamma',
        '  - [ ] **F6** nested main']
eq(L.branch_of(plan[1]), 'beta', 'a task targets a branch with | lane:')
eq(L.branch_of(plan[0]), '', 'no lane: the main branch')
eq(L.branch_of('- [ ] **F7** x\nprose | lane: beta'), '', 'only the first line counts')
eq(L.target(plan[1], 'main'), 'lane/beta', 'a branch task merges onto its lane')
eq(L.target(plan[0], 'main'), 'main', 'other tasks merge onto main')
eq(L.queue(plan), ['F1', 'F6'], 'the main queue holds no branch task')
eq(L.queue(plan, 'beta'), ['F2', 'F4'], 'a branch has its own queue of open tasks')
eq(L.queues(plan), {'': ['F1', 'F6'], 'beta': ['F2', 'F4'], 'gamma': ['B5']}, 'every queue')
eq(L.syncs_with_main('beta'), False, 'a branch is never synced with main by itself')

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    def g(*a):
        return subprocess.run(['git', *a], cwd=root, capture_output=True, text=True)
    g('init', '-q', '-b', 'main')
    g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'one')
    eq(L.names(root), [], 'no branches yet')
    eq(L.create(root, 'beta', 'main'), 'lane/beta', 'create makes the branch branch')
    head = g('rev-parse', 'lane/beta').stdout
    g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'two')
    eq(L.create(root, 'beta', 'main'), 'lane/beta', 'create again keeps the branch')
    eq(g('rev-parse', 'lane/beta').stdout, head, 'the branch did not move to main')
    eq(L.names(root), ['beta'], 'names lists the branchs')

print('branch queue:', 'FAIL' if fails else 'ok')
sys.exit(1 if fails else 0)
