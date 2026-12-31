"""F915: the gate pool keeps a pass per exact tree: the same stack tree gated twice runs once."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import gate_pool as G  # noqa: E402


def t_same_tree_runs_once():
    root = Path(tempfile.mkdtemp())
    kept = root / 'kept'
    tree = {'a': 'T1', 'b': 'T1', 'c': 'T2', 'f': 'T3', 'g': 'T3'}
    runs = root / 'runs'
    seen = {}

    def prepare(e, d):
        seen[d] = tree[e]

    cmd = lambda e, d: f'echo {e} >> {runs}; [ {e} != f ]'  # noqa: E731
    p = G.GatePool(root, cmd, size=1, can_start=lambda: True, prepare=prepare,
                   kept=lambda d: kept / f'{seen[d]}.pass')
    for e in ('a', 'b', 'c', 'f', 'g'):
        p.start(e)
        p.result(e, 20)
    st = {e: p.results[e].status for e in tree}
    eq(st, {'a': 'pass', 'b': 'pass', 'c': 'pass', 'f': 'fail', 'g': 'pass'}, 'results')
    eq(runs.read_text().split(), ['a', 'c', 'f', 'g'], 'same tree gated twice runs once; a failure is not kept')
    check((kept / 'T1.pass').exists(), 'the pass is kept')


def t_no_cache_without_repo():
    root = Path(tempfile.mkdtemp())
    p = G.GatePool(root, lambda e, d: 'true', size=1, can_start=lambda: True)
    eq(p.kept, None, 'a bare pool keeps no passes')


if __name__ == '__main__':
    sys.exit(report([t_same_tree_runs_once, t_no_cache_without_repo]))
