"""B1180: the merge queue takes the remote's commits in under the entry it builds, so the gate tests them and
the push after landing is a fast-forward."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import merge_run as R  # noqa: E402


def git(d, *a, ok=True):
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    if ok:
        assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r


def ident(d):
    git(d, 'config', 'user.email', 't@t')
    git(d, 'config', 'user.name', 't')


def setup(up_file, up_text):
    top = Path(tempfile.mkdtemp())
    git(top, 'init', '-q', '--bare', '-b', 'main', 'origin.git')
    d = top / 'repo'
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    ident(d)
    (d / 'README').write_text('x\n')
    (d / 'shared.txt').write_text('base\n')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    git(d, 'remote', 'add', 'origin', str(top / 'origin.git'))
    git(d, 'push', '-q', 'origin', 'main')
    for t, f in (('T1', 'T1.txt'), ('T2', 'shared.txt')):  # T2 edits the file a conflicting remote commit edits
        git(d, 'checkout', '-q', '-b', f'task/{t}', 'main')
        (d / f).write_text(f'{t}\n')
        git(d, 'add', '-A')
        git(d, 'commit', '-qm', f'{t} work')
        git(d, 'checkout', '-q', 'main')
    o = top / 'other'  # somebody else pushes to origin/main (a release)
    git(top, 'clone', '-q', str(top / 'origin.git'), 'other')
    ident(o)
    (o / up_file).write_text(up_text)
    git(o, 'add', '-A')
    git(o, 'commit', '-qm', 'pushed elsewhere')
    git(o, 'push', '-q', 'origin', 'main')
    return top, d


def fetch(d):
    git(d, 'fetch', '-q', 'origin', 'main')
    return git(d, 'rev-parse', 'refs/remotes/origin/main').stdout.strip()


def t_takes_remote_in():
    top, d = setup('release.txt', 'v1.5.1\n')
    fetches = []
    q = R.QueueRun(d, 'main', lambda t, g, s, f: 'test -e release.txt', size=2, root=top / 'gates',
                   can_start=lambda: True, log=lambda s: None, upstream=lambda: fetches.append(1) or fetch(d))
    q.add('T1')
    q.add('T2')
    check(q.run_until_empty(60), 'the queue empties')
    eq(q.landed, ['T1', 'T2'], 'both land: their gates saw the remote commit')
    eq(len(fetches), 1, 'one fetch serves the round, not one per tick')
    check((d / 'release.txt').exists(), 'main holds the remote commit')
    eq(git(d, 'push', '-q', 'origin', 'main', ok=False).returncode, 0, 'main pushes (a fast-forward)')
    eq(git(d, 'rev-parse', 'main').stdout, git(d, 'rev-parse', 'refs/remotes/origin/main').stdout,
       'origin/main equals main')


def t_conflict_to_repair():
    top, d = setup('shared.txt', 'remote\n')
    seen = {}
    q = R.QueueRun(d, 'main', lambda t, g, s, f: 'true', size=1, root=top / 'gates', can_start=lambda: True,
                   log=lambda s: None, upstream=lambda: fetch(d), repair=lambda t, why: seen.setdefault(t, why) and False)
    q.add('T2')
    check(q.run_until_empty(60), 'the queue empties')
    check('T2' in seen and 'conflict' in q.out.get('T2', ''),
          'a conflicting remote commit sends it to a repair', q.out)
    eq(q.landed, [], 'nothing landed half-built')


sys.exit(report([t_takes_remote_in, t_conflict_to_repair]))
