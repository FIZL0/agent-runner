"""B1258: the gate pool reads `[run] gates_max` and `before_start` from the run's loaded Config (state.C)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _check  # noqa: E402
from _check import check, eq, git, report  # noqa: E402
from agent_runner import gate_pool as GP, state  # noqa: E402


def _repo(toml: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix='gps-', dir=_check.TMP_ROOT))
    git(d, 'init', '-q')
    (d / 'runner.toml').write_text(toml, encoding='utf-8')
    (d / 'a').write_text('a\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-qm', 'init')
    state.init(d)
    return d


def test_gates_max():
    d = _repo('[run]\ngates_max = 2\n')
    eq(GP.gates_max(), 2, 'gates_max = 2 in a loaded Config gives 2')
    pool = GP.GatePool(d / 'gates', lambda e, p: 'sleep 5')
    eq(pool.size, 2, 'a pool made under gates_max = 2 has 2 gates')
    state.C.run['gates_max'] = 1  # a changed setting applies to a pool that is up
    eq(pool.start('a'), 1, 'the first entry starts')
    eq(pool.start('b'), None, 'a lowered gates_max keeps a second gate from starting')
    state.C.run['gates_max'] = 3
    check(pool.start('c') is not None, 'a raised gates_max lets another gate start')
    eq(pool.size, 3, 'the pool grows to the raised gates_max')
    pool.cancel('a')
    pool.cancel('c')


def test_before_start():
    d = _repo('[run]\ngates_max = 3\nbefore_start = "false"\n')
    check(not GP.memory_ok(), 'a failing before_start counts as memory short')
    pool = GP.GatePool(d / 'gates', lambda e, p: 'sleep 5')
    check(pool.start('a') is not None, 'the first gate always runs')
    eq(pool.start('b'), None, 'a failing before_start keeps a second gate from starting')
    state.C.run['before_start'] = 'true'
    check(GP.memory_ok(), 'a passing before_start lets gates start')
    pool.cancel('a')


if __name__ == '__main__':
    sys.exit(report([test_gates_max, test_before_start]))
