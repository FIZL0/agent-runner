"""F923: merge_blame finds every culprit of a red batch, both halves tested, in parallel worktrees when free."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, FAILED  # noqa: E402
from agent_runner import merge_blame as MB  # noqa: E402


def case(bad, n=8, dirs=('merge',), slots=1, unbuildable=()):
    used, peak, live, resets, lk = [], [0], [0], [], threading.Lock()

    def fails_in(g, d):
        with lk:
            used.append((tuple(g), d)); live[0] += 1; peak[0] = max(peak[0], live[0])
        time.sleep(0.02)
        with lk:
            live[0] -= 1
        if len(g) > 1 and set(g) & set(unbuildable):
            return None
        return bool(set(g) & set(bad))
    got = MB.blame([f'T{i}' for i in range(n)], [Path(x) for x in dirs], fails_in, resets.append, lambda: slots)
    return got, used, peak[0], resets


got, used, peak, resets = case({'T1', 'T6'})
check(got == ['T1', 'T6'], f'F923: both culprits of a red batch are found: {got}')
check(peak == 1 and resets == [Path('merge')], f'F923: one worktree runs one retest at a time and is reset: {peak} {resets}')
got, used, peak, resets = case({'T3', 'T4'}, dirs=('merge', 'blame2'), slots=2)
check(got == ['T3', 'T4'] and peak == 2, f'F923: with a free slot the halves run at once: {got} peak {peak}')
check({d for _, d in used} == {Path('merge'), Path('blame2')}, 'F923: each half gets a worktree of its own')
check(len(resets) == 2, 'F923: both worktrees are put back on the base')
got, _, peak, _ = case({'T3'}, dirs=('merge',), slots=2)
check(peak == 1 and got == ['T3'], 'F923: free slots but one worktree: one retest at a time')
got, _, _, _ = case(set(), n=4)
check(got == [], 'F923: no half fails alone (a clash): nobody is blamed')
got, _, _, _ = case({'T1'}, n=4, unbuildable={'T0'})
check(got == ['T1'], f'F923: a half that will not merge is tried task by task: {got}')
check(MB.failed_names(1, 'FAILED: tests/test_a.py\n', ['tests/test_a.py'], r'FAILED: (\S+)') is True, 'retest failed a name')
check(MB.failed_names(1, 'FAILED: tests/test_b.py\n', ['tests/test_a.py'], r'FAILED: (\S+)') is False, 'other failure')
check(MB.failed_names(None, '', ['x'], 'x') is None, 'no retest: None')
sys.exit(1 if FAILED else 0)
