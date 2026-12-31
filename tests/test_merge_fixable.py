"""F903: a red batch keeps riders whose files no failing suite covers."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import merge_fixable as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
bad = 0


def check(name, got, want):
    global bad
    ok = got == want
    bad += not ok
    print(('ok  ' if ok else 'FAIL'), name, '' if ok else f'got {got!r}, want {want!r}')


check('names give stems', M.failing_suites(['tests/test_a.py', 'test_b'], ''), {'test_a', 'test_b'})
check('gate output gives stems', M.failing_suites([], '== tests/test_x.py\nFAILED or timed out: tests/test_x.py\n'), {'test_x'})
check('nothing named', M.failing_suites([], 'boom'), set())

pick = M.load_map(ROOT)
check('the repo map loads', pick is not None, True)
files = {'A': ['agent_runner/merge_fixable.py'], 'B': ['journal/x.md', 'plan/x.md'], 'C': ['agent_runner/config.py']}
got = M.touching(['A', 'B'], {'test_merge_fixable'}, files.get, pick, ROOT)
check('only the matching task goes out', got, ['A'])
check('a core file touches every suite', M.touching(['C'], {'test_merge_fixable'}, files.get, pick, ROOT), ['C'])
check('no map: no split', M.touching(['A'], {'test_x'}, files.get, None, ROOT), None)
check('unknown files: no split', M.touching(['Z'], {'test_x'}, files.get, pick, ROOT), None)
with tempfile.TemporaryDirectory() as d:
    check('no tools/test_since.py: no map', M.load_map(Path(d)), None)


def fake_git(*a, cwd=None):
    t = a[-1].split('task/')[-1]
    return subprocess.CompletedProcess(a, 0, '\n'.join(files[t]) + '\n', '')


why = 'FAILED or timed out: tests/test_merge_fixable.py'
check('split_red puts out A only', M.split_red('B', ['A'], [], why, ROOT, 'base', fake_git), ['A'])
check('all touch: split as before', M.split_red('A', ['C'], [], why, ROOT, 'base', fake_git), None)
check('none touch: split as before', M.split_red('B', [], [], why, ROOT, 'base', fake_git), None)


# T325: a red batch on a real repo: real task branches, real `git diff`, the real gate's output, this
# repo's tools/test_since.py; red_out puts out only the task that touches the failing suite.
def real_git(*a, cwd=None):
    return subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    r = Path(d)
    for sub in ('tools', 'tests', 'agent_runner', 'journal'):
        (r / sub).mkdir()
    (r / 'tools' / 'test_since.py').write_text((ROOT / 'tools' / 'test_since.py').read_text())
    (r / 'agent_runner' / 'merge_fixable.py').write_text('x = 1\n')
    (r / 'tests' / 'test_merge_fixable.py').write_text('import sys; sys.exit(0)\n')
    for c in (['init', '-q', '-b', 'main'], ['add', '-A'],
              ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base']):
        real_git(*c, cwd=r)
    for t, path in (('A', 'agent_runner/merge_fixable.py'), ('B', 'journal/b.md')):
        real_git('checkout', '-qb', f'task/{t}', 'main', cwd=r)
        (r / path).write_text('changed\n')
        real_git('add', '-A', cwd=r)
        real_git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', t, cwd=r)
    real_git('checkout', '-q', 'main', cwd=r)
    # the batch is red: the merged A breaks its suite, and the gate says so as the gate prints it
    gate = '== tests/test_merge_fixable.py\nFAILED or timed out: tests/test_merge_fixable.py\n'
    alone, lines = set(), []
    out = M.red_out('B', ['A'], [], gate, r, 'main', real_git, alone, lines.append)
    check('live red batch: only A goes out', out, ['A'])
    check('live red batch: A merges alone', alone, {'A'})
    check('live red batch: the log names A', 'A touch the failing suites' in ''.join(lines), True)
    alone2 = set()
    out = M.red_out('B', ['A'], [], 'boom', r, 'main', real_git, alone2, lines.append)
    check('live red batch, no suite named: split as before', (out, alone2), (None, set()))

sys.exit(1 if bad else 0)
