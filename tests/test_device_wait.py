#!/usr/bin/env python3
"""B1146: a task blocked for a missing device the project has a tool for waits on the device, not under Needs you,
and reopens by itself once the device's check sees it again (several tasks alike).

    python3 tests/test_device_wait.py        (a temp repo, a few seconds)
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, report

from agent_runner import plan as P, until_watch as W  # noqa: E402
from agent_runner import state as state_m
from agent_runner import device_wait as D
from agent_runner.config import cfg

PLAN = '''# TODO

### Next

- [ ] **B637** one
- [ ] **T140** two
- [ ] **F574** three
- [ ] **T9** other
'''


def make_repo(tmp: Path) -> tuple[Path, Path]:
    repo, there = tmp / 'proj', tmp / 'plugged-in'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text(PLAN, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text(
        '[run]\ntest = "true"\nremote = false\n'
        f'[run.tools.iphone15]\ncheck = "test -e {there}"\nlabel = "iPhone 15 Pro"\n'
        f'[run.tools.iphone7]\ncheck = "true"\nlabel = "iPhone 7"\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo, there


def boxes(repo: Path) -> dict[str, str]:
    return {t: b for _, b, t, _, _ in P.iter_tasks(P.lines(repo / 'plan/TODO.md'))}


def on_needs(repo: Path, tid: str) -> bool:
    """Whether the task's block asks a person (what Needs you lists)."""
    ls = P.lines(repo / 'plan/TODO.md')
    i = P._find(ls, tid)
    tail = ls[i + len(P._item_block(ls, i)) - 1]
    at = P._block_at(tail)
    return at >= 0 and not P.until_of(ls, i) and P.asking(tail[at:].strip())


def test_match(repo: Path):
    print('the line names a device the project has a tool for')
    c = cfg(repo)
    eq(D.device_tool('BLOCKED: Plug the iPhone 15 Pro into USB and unlock it', c), 'iphone15', 'by its label')
    eq(D.device_tool('BLOCKED: plug in iphone7 please', c), 'iphone7', 'by its name')
    eq(D.device_tool('BLOCKED: Log in to Cloudflare again', c), None, 'no device named')
    eq(D.device_tool('DECIDE: test on the iPhone 15 Pro or not? [Yes / No]', c), None, 'a question stays a question')
    a = argparse.Namespace(blocked='BLOCKED: x on iPhone 7', until='check:vm', after=None)
    eq(D.fill_until(a, c), None, 'a given --until is kept')


def test_reopen(repo: Path, there: Path):
    print('three tasks blocked on the absent phone leave Needs you and reopen once it is plugged in')
    import os
    os.chdir(repo)
    c = cfg(repo)
    for tid in ('B637', 'T140', 'F574'):
        a = argparse.Namespace(blocked='BLOCKED: Plug the iPhone 15 Pro into USB and unlock it', until=None, after=None)
        D.fill_until(a, c)
        P.block(tid, a.blocked, todo=repo / 'plan/TODO.md', until=a.until.split(',') if a.until else None)
    P.block('T9', 'BLOCKED: Log in to Cloudflare again', todo=repo / 'plan/TODO.md', after=[])
    git(repo, 'commit', '-qam', 'blocked')
    for tid in ('B637', 'T140', 'F574'):
        check(not on_needs(repo, tid), f'{tid} is not under Needs you')
    check(on_needs(repo, 'T9'), 'a login block still asks the person')
    eq(W.round_('main', now=1000.0), [], 'phone absent: nothing reopens')
    eq(boxes(repo)['B637'], '~', 'still waits')
    there.write_text('', encoding='utf-8')
    eq(sorted(W.round_('main', now=2000.0)), ['B637', 'F574', 'T140'], 'all three reopen with no person action')
    b = boxes(repo)
    eq([b['B637'], b['T140'], b['F574'], b['T9']], [' ', ' ', ' ', '~'], 'queued again; the login one waits on')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    repo, there = make_repo(tmp)
    state_m.init(repo)
    return report([lambda: test_match(repo), lambda: test_reopen(repo, there)])


if __name__ == '__main__':
    sys.exit(main())
