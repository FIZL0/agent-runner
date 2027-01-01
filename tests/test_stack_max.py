"""F913: [run] stack_max caps how many merge-queue entries are stacked and gated at once."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import eq, report  # noqa: E402
from agent_runner import config as CF, merge_queue as MQ, merge_run as R  # noqa: E402


def run(settings, size=6):
    top = Path(tempfile.mkdtemp())
    return R.QueueRun(top, 'main', lambda *a: 'true', size=size, root=top / 'gates', log=lambda s: None,
                      settings=lambda: settings)


def t_default():
    eq(CF.DEFAULTS['run']['stack_max'], 0, 'default is 0 (= gates_max)')
    eq(run({}).queue.depth, 6, 'stack_max 0 follows the gate pool size')
    eq(run({'stack_max': 3}).queue.depth, 3, 'stack_max 3 caps the stack')
    eq(run({'stack_max': 1}).queue.depth, 2, 'never below 2')


def t_cap_and_red_head():
    q = run({'stack_max': 3}).queue
    for i in range(6):
        q.add(f'T{i}')
    started = q.to_test()
    eq([t for t, _ in started], ['T0', 'T1', 'T2'], 'only 3 of 6 are gated')
    behind = [e.task for e in q.entries if e.state == MQ.TESTING and 'T0' in e.base]
    q.failed('T0', started[0][1])
    eq(len(behind) <= 2, True, f'a red head fails at most 2 gates behind it ({behind})')
    eq([t for t, _ in q.to_test()][:3], ['T1', 'T2', 'T3'], 'after it, the next 3 are gated')


sys.exit(report([t_default, t_cap_and_red_head]))
