"""F911c: ended sessions' logs, this repo's temp folders, merged task worktrees."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import waste_logs  # noqa: E402

fails = 0


def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += not ok


def age(p, t):
    os.utime(p, (t, t), follow_symlinks=False)


def git(d, *a):
    subprocess.run(['git', '-C', str(d), *a], check=True, capture_output=True,
                   env={**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't',
                        'GIT_COMMITTER_EMAIL': 't@t'})


now = time.time()
old = now - waste_logs.MERGED_AGE - 60
U = '00000000-0000-0000-0000-00000000000'
with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    home = root / 'home'
    home.mkdir()
    big = b'x' * (waste_logs.LOG_SIZE + 1)
    ended, live, small, fresh, slot = (home / f'{U}1.log', home / f'{U}2.log', home / f'{U}3.log',
                                       home / f'{U}4.log', home / 'slot1.log')
    for p in (ended, live, fresh, slot):
        p.write_bytes(big)
    small.write_bytes(b'x')
    for p in (ended, small, fresh):
        p.with_suffix('.exit').write_text('0')
    for p in (ended, live, small, slot):
        age(p, old)
    used = []
    rl = waste_logs.removable_logs(home, now, used)
    check('ended big idle log goes', rl == [ended])
    check('log in use stays', waste_logs.removable_logs(home, now, [str(ended)]) == [])
    ch = {c['path'] for c in waste_logs.choices([home])}
    check('big logs of no ended session are a choice', ch == {str(live), str(slot)})
    check('choice tells its size', all(c['size'] == len(big) for c in waste_logs.choices([home])))

    tmp = root / 'tmp'
    tmp.mkdir()
    mine, mine_new, other, busy = tmp / 'premerge-X1-ab', tmp / 'ar-dev-cd', tmp / 'someone-else', tmp / 'need-sweep-z'
    for d in (mine, mine_new, other, busy):
        (d / 'f').mkdir(parents=True)
    for d in (mine, other, busy):
        for p in (d / 'f', d):
            age(p, old)
    lnk = tmp / 'push-left-link'
    lnk.symlink_to(mine)
    found = waste_logs.temp_folders([tmp])
    check('only this repo\'s temp folders, no symlink', found == sorted([mine, mine_new, busy]))
    rt = waste_logs.removable_temps([tmp], now, [str(busy / 'f')])
    check('idle temp folder goes, recent or busy stays', rt == [mine])

    # worktrees on a real git repo
    origin, repo = root / 'origin.git', root / 'repo'
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(origin)], check=True)
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(repo)], check=True)
    (repo / 'a').write_text('a')
    git(repo, 'add', 'a')
    git(repo, 'commit', '-qm', 'a')
    git(repo, 'remote', 'add', 'origin', str(origin))
    git(repo, 'push', '-q', 'origin', 'main')
    wt = home / 'worktrees'
    merged, dirty, unpushed = wt / 'm', wt / 'd', wt / 'u'
    git(repo, 'worktree', 'add', '-q', '-b', 'task/m', str(merged), 'main')
    git(repo, 'worktree', 'add', '-q', '-b', 'task/d', str(dirty), 'main')
    git(repo, 'worktree', 'add', '-q', '-b', 'task/u', str(unpushed), 'main')
    (dirty / 'new').write_text('work')
    (unpushed / 'b').write_text('b')
    git(unpushed, 'add', 'b')
    git(unpushed, 'commit', '-qm', 'b')
    git(repo, 'merge', '-q', 'task/u')
    check('merged pushed clean tree may go', waste_logs.worktree_keeps(merged) == '')
    check('uncommitted tree stays', waste_logs.worktree_keeps(dirty) == 'uncommitted files')
    check('unpushed tree stays even if merged', 'unpushed' in waste_logs.worktree_keeps(unpushed))
    written = lambda d: old  # noqa: E731
    check('only the merged one is removable',
          waste_logs.removable_worktrees(home, now, [], written) == [merged])
    check('recent merged tree stays',
          waste_logs.removable_worktrees(home, now, [], lambda d: now) == [])

    proc = root / 'proc'
    proc.mkdir()
    out = waste_logs.clean([home], [tmp], now, proc=proc, size=lambda p: 7, written=lambda d: (
        now if d == mine_new else old))
    kinds = {(o['kind'], o['path']) for o in out}
    check('clean removes log, temp, merged worktree',
          kinds == {('log', str(ended)), ('temp', str(mine)), ('temp', str(busy)), ('worktree', str(merged))})
    check('clean keeps the rest', live.exists() and slot.exists() and small.exists() and fresh.exists()
          and mine_new.exists() and other.exists() and dirty.exists() and unpushed.exists() and (repo / 'a').exists())
    check('git forgets the removed worktree', str(merged) not in subprocess.run(
        ['git', '-C', str(repo), 'worktree', 'list'], capture_output=True, text=True).stdout)

sys.exit(1 if fails else 0)
