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


def live_red_batch():
    """T341: merge.blame on a real red batch: a real repo, real task branches, the real retest command run in the
    merge worktree and `blame2` at once; it names both culprits and leaves both worktrees clean at the base."""
    import os
    import tempfile
    from _check import git
    from _names import patched
    from agent_runner import merge as M, state
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['CLAUDE_CONFIG_DIR'] = tmp
        repo, spans = Path(tmp) / 'proj', Path(tmp) / 'spans'
        repo.mkdir()
        spans.mkdir()
        git(repo, 'init', '-q', '-b', 'main')
        # the retest: records when it ran, then fails tests/test_x.py when a culprit's file is in the tree
        (repo / 'retest.py').write_text(
            'import os, sys, time, uuid\nt0 = time.time()\ntime.sleep(0.4)\n'
            f'open(os.path.join({str(spans)!r}, uuid.uuid4().hex), "w").write(f"{{t0}} {{time.time()}} {{os.getcwd()}}")\n'
            'bad = [f for f in os.listdir(".") if f.startswith("bad_")]\n'
            'print("FAILED: tests/test_x.py" if bad else "ok")\nsys.exit(1 if bad else 0)\n', encoding='utf-8')
        (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n'
                                          'retest = "python3 retest.py {names}"\nfailures = \'FAILED: (\\S+)\'\n',
                                          encoding='utf-8')
        (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'start')
        base = git(repo, 'rev-parse', 'HEAD').strip()
        tids = [f'T{i}' for i in range(6)]
        for t in tids:
            git(repo, 'checkout', '-q', '-b', f'task/{t}', base)
            (repo / (f'bad_{t}.py' if t in ('T1', 'T4') else f'{t}.py')).write_text(f'# {t}\n', encoding='utf-8')
            git(repo, 'add', '-A')
            git(repo, 'commit', '-qm', t)
        git(repo, 'checkout', '-q', 'main')
        state.init(repo)
        M.C.run['retest'], M.C.run['failures'] = 'python3 retest.py {names}', r'FAILED: (\S+)'
        from agent_runner import merge_blame as MB
        old_free, MB.free_slots = MB.free_slots, lambda: 2
        try:
            with patched('log', lambda *a, **k: None), patched('ROOT', repo):
                d = M.worktree('merge', 'main')
                got = M.blame(tids, d, base, ['tests/test_x.py'], 'main')
                d2 = d.parent / 'blame2'
                check(got == ['T1', 'T4'], f'T341: a live red batch names both culprits: {got}')
                runs = [f.read_text().split(' ', 2) for f in spans.iterdir()]
                where = {Path(w).name for _, _, w in runs}
                check(where == {'merge', 'blame2'}, f'T341: retests ran in both worktrees: {where}')
                iv = sorted((float(a), float(b)) for a, b, _ in runs)
                overlap = any(iv[i + 1][0] < iv[i][1] for i in range(len(iv) - 1))
                check(overlap, f'T341: two retests ran at the same time: {iv}')
                for w in (d, d2):
                    head = git(w, 'rev-parse', 'HEAD').strip()
                    dirty = git(w, 'status', '--porcelain', '--untracked-files=no').strip()
                    check(head == base and not dirty, f'T341: {w.name} is left clean at the base: {head} {dirty!r}')
        finally:
            MB.free_slots = old_free


live_red_batch()
sys.exit(1 if FAILED else 0)
