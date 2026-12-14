import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import branch_cleanup as bc, branches  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


refs = [('main', 'a'), ('task/F1', 'x'), ('task/F2', 'x'), ('task/F3', 'x'), ('wip/F4-x', 'x'),
        ('feature', 'Ann'), ('old', 'Bob')]
rows = branches.rows(refs, {'task/F3': '/w/s3'}, 'main')
c = {r['branch']: r for r in bc.plan(rows, {'old', 'task/F3'}, {'F2', 'F3', 'F4'})}
check('done task branch is abandoned', c.get('task/F1', {}).get('reason') == 'abandoned')
check('open task branch kept', 'task/F2' not in c)
check('branch in a worktree kept even when merged', 'task/F3' not in c)
check('merged person branch offered', c.get('old', {}).get('reason') == 'merged' and c['old']['owner'] == 'Bob')
check('unmerged person branch kept', 'feature' not in c)
check('parked branch kept', 'wip/F4-x' not in c)
check('main never listed', 'main' not in c)
check('empty text', bc.text([], False) == 'No branches to clean up.')
check('text names owner', 'task F1' in bc.text(list(c.values()), False))
sys.exit(1 if fails else 0)
