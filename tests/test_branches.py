"""F731a: the branches list (agent_runner/branches.py)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import branches as B  # noqa: E402

fails = 0


def eq(got, want, what):
    global fails
    ok = got == want
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else f'\n         got {got!r}\n         want {want!r}'))
    fails += not ok


refs = [('main', 'Ann'), ('task/F12a', 'Bot'), ('wip/B7-2', 'Bot'), ('pr/F3', 'Bot'), ('lane/beta', 'Ann'),
        ('experiment', 'Ann'), ('leftover/F9', 'Bot')]
rs = B.rows(refs, {'task/F12a': '/x/slots/s3', 'experiment': '/home/ann/exp'}, 'main')
by = {r['branch']: r for r in rs}
eq('main' in by, False, 'the main branch is not in progress')
eq((by['task/F12a']['task'], by['task/F12a']['owner'], by['task/F12a']['by']), ('F12a', 'slot 3', 'session'),
   'a task branch in a slot is owned by that slot, for its task')
eq((by['wip/B7-2']['kind'], by['wip/B7-2']['task'], by['wip/B7-2']['owner']), ('parked', 'B7', 'task B7'),
   'a parked branch belongs to its task')
eq(by['pr/F3']['kind'], 'pull request', 'pr/ is a pull request')
eq(by['leftover/F9']['owner'], 'task F9', 'leftover/ belongs to its task')
eq((by['lane/beta']['kind'], by['lane/beta']['owner'], by['lane/beta']['by']), ('lane', 'Ann', 'person'),
   'a lane is owned by the person who last committed on it')
eq(by['experiment']['owner'], 'session in /home/ann/exp', 'a branch checked out elsewhere names that session')
eq(rs[-1]['branch'], 'experiment', 'plain branches come last')
eq(B.text([]), 'No branches in progress.', 'empty list says so')
eq('slot 3' in B.text(rs), True, 'the text shows the owner')

ls = B.link(B.rows([('lane/beta', 'Ann'), ('lane/solo', 'Ann'), ('task/F1', 'Bot')], {}, 'main'),
            {'web': ['main', 'lane/beta'], 'api': ['lane/beta', 'lane/x']})
lb = {r['branch']: r for r in ls}
eq(lb['lane/beta']['linked'], ['api', 'web'], 'a lane of the same name in other repos is linked')
eq(lb['lane/solo']['linked'], [], 'a lane alone is not linked')
eq('linked' in lb['task/F1'], False, 'only lanes are linked')
eq('linked: api, web' in B.text(ls), True, 'the text names the linked repos')

with tempfile.TemporaryDirectory() as d:
    def g(*a):
        subprocess.run(['git', *a], cwd=d, check=True, capture_output=True)
    g('init', '-q', '-b', 'main')
    g('-c', 'user.name=Ann', '-c', 'user.email=a@x', 'commit', '-q', '--allow-empty', '-m', 'x')
    g('branch', 'task/F1')
    g('worktree', 'add', '-q', str(Path(d) / 's2'), 'task/F1')
    got = B.rows(*B.read(Path(d)), 'main')
    eq([(r['branch'], r['owner']) for r in got], [('task/F1', 'slot 2')], 'read: git refs and worktrees')
    eq(B.other_branches([d, str(Path(d) / 'nope')]), {Path(d).name: ['main', 'task/F1']},
       'other_branches reads another repo; a missing folder gives none')

sys.exit(1 if fails else 0)
