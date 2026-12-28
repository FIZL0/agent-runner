#!/usr/bin/env python3
"""Worktrees keep builds warm, within limits: slot_max_gb, min_free_gb, and slots past the count removed.

    python3 tests/test_disk.py          (temp repos, a few seconds)
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import loop, slot_prep, slots, state as S  # noqa: E402


def make(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q')
    (repo / 'a.py').write_text('# a\n')
    (repo / 'data').mkdir()
    (repo / 'data/big.bin').write_bytes(b'd' * 3_000_000)  # a `links` target: never the slot's size
    (repo / 'runner.toml').write_text('[run]\nslot_max_gb = 0.002\nmin_free_gb = 20\nlinks = ["data"]\n')
    (repo / '.gitignore').write_text('.runner/\nbuild/\ndata\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def build(d: Path, mb: int) -> None:
    (d / 'build').mkdir(exist_ok=True)
    (d / 'build/out.o').write_bytes(b'x' * mb * 1_000_000)


def test_disk(tmp: Path):
    repo = make(tmp)
    S.init(repo)
    said: list[str] = []
    S.log = loop.log = slots.log = lambda msg, *kind, **fields: said.append(msg)

    print('slot_max_gb')
    d = slots.worktree(1, 'main')
    check((d / 'data').is_symlink(), 'the slot has its link')
    build(d, 1)
    check(not slots.trim(d, 'slot 1'), 'a slot under the cap is left warm (the 3 MB link does not count)')
    build(d, 3)
    check(slots.trim(d, 'slot 1'), 'one over it is cleaned')
    check(not (d / 'build').exists() and (d / 'a.py').exists(), 'its build output goes, tracked files stay')
    has('\n'.join(said), r'slot 1: .* GB, over \[run\] slot_max_gb .*removed .*build/out\.o', 'and says so')
    slots.worktree(1, 'main')
    check((d / 'data').is_symlink() and (repo / 'data/big.bin').exists(), 'the link comes back; its target was never touched')

    print('over the cap, the stale parts go first')
    (d / 'build/old').mkdir(parents=True)
    (d / 'build/old/task.o').write_bytes(b'o' * 1_500_000)
    (d / 'build/old/more.o').write_bytes(b'o' * 1_500_000)
    (d / 'build/warm').mkdir()
    (d / 'build/warm/lib.o').write_bytes(b'w' * 900_000)
    week = time.time() - 7 * 86400
    for f in (d / 'build/old').iterdir():
        os.utime(f, (week, week))
    check(slots.trim(d, 'slot 1'), 'a slot over the cap is trimmed')
    check(not (d / 'build/old').exists(), 'what an old task left goes')
    check((d / 'build/warm/lib.o').exists(), 'what was built lately stays warm')
    has(said[-1], r'removed the least recently written build output \(build/old/', 'and says what went')
    (d / 'build/warm/lib.o').unlink()

    print('T250: incrementals go first, dependency builds only while over the cap')
    (d / 'build/incremental').mkdir(parents=True)
    (d / 'build/incremental/i.o').write_bytes(b'i' * 1_200_000)
    (d / 'build/deps').mkdir()
    (d / 'build/deps/dep.o').write_bytes(b'd' * 1_200_000)
    for f in (d / 'build/deps/dep.o',):
        os.utime(f, (week, week))  # older than the incrementals: age alone would take it first
    check(slots.trim(d, 'slot 1'), 'over the cap: trimmed')
    check(not (d / 'build/incremental').exists(), 'the incrementals go')
    check((d / 'build/deps/dep.o').exists(), 'the dependency build stays once under the cap')
    (d / 'build/deps/dep.o').unlink()

    print('min_free_gb')
    build(d, 1)
    real = loop.free_gb
    loop.free_gb = lambda: 5.0
    try:
        check(loop.low_disk([1]), 'low disk: no new task starts')
        check(not (d / 'build').exists(), 'and the free slots were cleaned first, small or not')
        has('\n'.join(said), r'disk: 5\.0 GB free, under \[run\] min_free_gb', 'it says why once')
        n = len(said)
        loop.low_disk([1])
        eq(len(said), n, 'and only once')
    finally:
        loop.free_gb = real
    loop.free_gb = lambda: 50.0
    try:
        check(not loop.low_disk([1]), 'room again: tasks start')
    finally:
        loop.free_gb = real

    print('slots past the count')
    s2, s3 = slots.worktree(2, 'main'), slots.worktree(3, 'main')
    build(s2, 1)
    (s3 / 'notes.txt').write_text('uncommitted\n')
    loop.free_gb = lambda: 100.0  # F500: room enough to keep an unused slot as a spare
    loop.drop_extra_slots(1, set())
    time.sleep(0.5)
    check(not s2.exists(), 'an unused slot past the count leaves its place')
    spare = [p for p in s2.parent.glob('.spare-s2-*')]
    check(len(spare) == 1 and (spare[0] / 'build/out.o').exists(), 'kept as a spare, its build warm')
    has('\n'.join(said), r'slot 2: past the 1 slots and unused: kept as a spare', 'and says so')
    s5 = slots.worktree(5, 'main')
    check((s5 / 'build/out.o').exists() and not spare[0].exists(), 'the next new slot reuses the spare')
    eq(git(s5, 'rev-parse', 'HEAD'), git(repo, 'rev-parse', 'main'), 'on the branch asked for')
    has('\n'.join(said), r'worktree s5: reusing the spare', 'and logs the step')
    s6 = slots.worktree(6, 'main')
    check((s6 / 'a.py').exists(), 'with no spare a new worktree is checked out')
    has('\n'.join(said), r'worktree s6: building it took', 'and its time is logged')
    git(s5, 'checkout', '-q', '--detach')
    loop.free_gb = lambda: 30.0  # under twice min_free_gb: no spare kept
    loop.drop_extra_slots(1, {6})
    time.sleep(0.5)
    check(not s5.exists() and not list(s5.parent.glob('.spare-*')), 'short of disk, an unused slot is removed')
    loop.free_gb = real
    check(str(s2) not in git(repo, 'worktree', 'list'), 'and git forgets the worktree')
    print('worktrees prepared at once')
    ts = slot_prep.prepare([7, 8, 1], 'main', slots.worktree)
    for t in ts:
        t.join(30)
    check(len(ts) == 2 and (s2.parent / 's7/a.py').exists() and (s2.parent / 's8/a.py').exists(),
          'the missing slots are built in parallel')
    check(s3.exists(), 'one with uncommitted work is kept')
    has('\n'.join(said), r'slot 3: past the 1 slots, but it has uncommitted work', 'and says why')
    check(d.exists(), 'a slot within the count is never touched')
    s4 = slots.worktree(4, 'main')
    loop.drop_extra_slots(1, {4})
    check(s4.exists(), 'nor one a session still runs in')


def test_main_clean_f688(tmp: Path) -> None:
    """F688: [run] main_clean runs once a day, not twice; false skips it; a failing command is logged, never raised."""
    import threading
    from agent_runner import main_clean as M
    root, stamp, said = tmp / 'main', tmp / 'notes' / 'main_clean.json', []
    say = lambda text, kind=None: said.append(text)  # noqa: E731
    root.mkdir()
    lock = threading.Lock()
    eq(M.command('auto', root), '', 'auto with no clean-up script: nothing')
    (root / 'tools').mkdir()
    (root / 'tools/context_prune.py').write_text('')
    has(M.command('auto', root), 'context_prune.py --delete', 'auto: the project\'s own clean-up')
    eq(M.command(False, root), '', 'false: off')
    cmd = 'echo x >> ran.txt'
    now = 1_000_000.0
    check(M.tick(cmd, root, stamp, say, lock, low=False, now=now, wait=True), 'runs the first time')
    check(not M.tick(cmd, root, stamp, say, lock, low=False, now=now + 3600, wait=True), 'not twice a day')
    check(M.tick(cmd, root, stamp, say, lock, low=True, now=now + 3600, wait=True), 'again when the disk is low')
    check(M.tick(cmd, root, stamp, say, lock, low=False, now=now + 3600 + 86400, wait=True), 'the next day')
    eq((root / 'ran.txt').read_text().count('x'), 3, 'ran three times')
    has(said[0], 'freed', 'logs what it freed')
    from agent_runner import status
    ev = {'time': '2026-12-07T10:00:00', 'kind': M.EV_MAIN_CLEAN, 'text': said[0]}
    check(status.since_event(ev, {}) and 'freed' in status.since_event(ev, {})[2], '`since` shows it')
    check(not M.tick(False, root, tmp / 's2.json', say, lock, low=True, now=now, wait=True), 'false skips it')
    with lock:
        M.tick('echo y > held.txt', root, tmp / 's3.json', say, lock, low=False, now=now, wait=True)
    check(not (root / 'held.txt').exists(), 'never during a merge')
    n = len(said)
    M.tick('exit 3', root, tmp / 's4.json', say, lock, low=False, now=now, wait=True)
    check(len(said) == n + 1 and 'failed' in said[-1], 'a failing command is logged', said[-1:])


def main() -> int:
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as t2:
        return report([lambda: test_disk(Path(t)), lambda: test_main_clean_f688(Path(t2))])


if __name__ == '__main__':
    sys.exit(main())
