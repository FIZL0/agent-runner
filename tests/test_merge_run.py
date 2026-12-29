"""B1239: a merge-queue entry out for a repair with no repair session running does not hold a due restart."""
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import loop_upgrade as LU, merge_queue as MQ, merge_run as R  # noqa: E402


class Run:
    def __init__(self, merging):
        self.merging, self.held_merges, self.restart_due, self.restart_since = merging, [], False, None


def upgrade_tick(run) -> bool:
    """loop_upgrade.upgrade_tick with changed code waiting: True when it restarted."""
    went = []
    keep = {k: getattr(LU, k) for k in ('auto_upgrade', 'watch_code', 'restart_if_upgraded', 'on_person',
                                        'start_held', 'stopping')}
    LU.auto_upgrade = LU.watch_code = LU.start_held = lambda *a, **k: None
    LU.on_person = LU.stopping = lambda *a, **k: False
    LU.restart_if_upgraded = lambda: went.append(1)
    held = LU.CODE.get('held')
    LU.CODE['held'] = True
    try:
        LU.upgrade_tick(run)
    finally:
        for k, v in keep.items():
            setattr(LU, k, v)
        LU.CODE['held'] = held
    return bool(went)


def t_stale_repair_does_not_hold_restart():
    top = Path(tempfile.mkdtemp())
    q = R.QueueRun(top, 'main', lambda *a: 'true', size=1, root=top / 'gates', log=lambda s: None)
    q.queue = MQ.MergeQueue()
    q.queue.evicted.append('S1')  # 'Being repaired' in the queue, but no repair session runs for it
    stop = threading.Event()
    t = threading.Thread(target=stop.wait, args=(60,), name='merge:S1', daemon=True)  # its landing() waits
    t.start()
    R._RUNS[('b1239-test', 'main')] = q
    try:
        eq(R.stale_repairs(), {'S1'}, 'the entry with no repair session is stale')
        eq(R.restart_holders([t]), [], 'its merge thread does not hold the restart')
        check(upgrade_tick(Run([t])), 'the run restarts on the changed code (the restarted run merges S1 again)')
        q.repairing = 'S1'  # a repair session runs for it now
        eq(R.restart_holders([t]), [t], 'a merge whose repair session runs holds the restart')
        check(not upgrade_tick(Run([t])), 'the run waits for that repair')
    finally:
        stop.set()
        R._RUNS.pop(('b1239-test', 'main'), None)


def t_run_gate_cmd_narrows_cargo_only():
    """B1295: the run's gate narrows only the bare `cargo test`; fmt and clippy stay; never a Python suite alone."""
    from agent_runner import state
    import types
    keep = state.C
    C = state.C = types.SimpleNamespace(run={'test': 'cargo fmt --check && cargo clippy && cargo test'})
    try:
        d = Path(tempfile.mkdtemp())
        eq(R.run_gate_cmd('X', d, ['cargo:app:a'], False),
           'cargo fmt --check && cargo clippy && cargo test -p app --test a', 'only cargo test narrowed')
        eq(R.run_gate_cmd('X', d, ['cargo:app:a'], True), C.run['test'], 'a whole gate is `test`')
        eq(R.run_gate_cmd('X', d, ['test_x.py'], False), C.run['test'], 'a suite not in this tree: `test` whole')
    finally:
        state.C = keep


sys.exit(report([t_run_gate_cmd_narrows_cargo_only, t_stale_repair_does_not_hold_restart]))
