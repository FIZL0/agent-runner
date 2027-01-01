"""T334: run B1371's path against a real git repo with real uncommitted edits (a stand-in main checkout)."""
import subprocess, sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent_runner import merge_retry as MR, state

with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    g = lambda *a, **k: subprocess.run(['git', *a], cwd=k.get('cwd', d), capture_output=True, text=True)
    g('init', '-q'); g('config', 'user.email', 'x@x'); g('config', 'user.name', 'x')
    (d / 'a.py').write_text('1\n'); g('add', '.'); g('commit', '-qm', 'one')
    (d / 'a.py').write_text('2\n')  # the person's uncommitted edit
    state.git = lambda *a, **k: g(*a)  # edited() reads this repo instead of the main checkout
    print('edited before:', state.edited())
    glog = Path(tempfile.mkdtemp()) / 'gate.log'  # outside the repo, or it counts as an edit
    glog.write_text('uncommitted edits in the main checkout to files the merge changes: a.py')
    threading.Timer(2, lambda: (g('commit', '-qam', 'person commits'))).start()
    calls = []
    t0 = time.monotonic()
    why = MR.repair('T9', 'main', d, glog, repair_merge=lambda *a: calls.append(1), git=g, log=print,
                    edits=lambda: MR.wait_edits(limit=30, step=0.5))
    took = time.monotonic() - t0
    print('why:', why, 'repair sessions:', len(calls), f'waited {took:.1f}s', 'edited after:', state.edited())
    ok = why == MR.RERUN_WHY and not calls and 1.5 < took < 10 and not state.edited()
    print('PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)
