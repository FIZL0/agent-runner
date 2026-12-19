"""F818: a card about unpushed commits on the shared branch never stays under Needs you: while main is ahead of
its remote a release task is queued and the card closes; once main is in sync the card closes too."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import outcome, unpushed_main  # noqa: E402

F = outcome.from_flags
ENV = ['-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']


def git(cwd: Path, *a: str) -> str:
    return subprocess.run(['git', *ENV, *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


def repo(t: Path) -> Path:
    bare, root = t / 'origin.git', t / 'main'
    git(t, 'init', '-q', '--bare', '-b', 'main', str(bare))
    git(t, 'init', '-q', '-b', 'main', str(root))
    git(root, 'commit', '-q', '--allow-empty', '-m', 'one')
    git(root, 'remote', 'add', 'origin', str(bare))
    git(root, 'push', '-q', 'origin', 'main')
    return root


class C(Conf):
    master_branch = 'main'
    push_remote = 'origin'


def card(c, tid: str) -> None:
    with c.done.open('a', encoding='utf-8') as f:
        f.write(f'- [x] **{tid}** Release\n')
    outcome.on_done(c, tid, f'{tid} x', F('not-possible', next="Publish main's unpushed commits to origin"))


def ids(c) -> list[str]:
    return [r[1] for r in outcome.asks(c)]


def test_rule():
    check(unpushed_main.about_unpushed({'next': "Publish main's 2 unpushed commits"}), 'the card is about unpushed')
    check(not unpushed_main.about_unpushed({'next': 'try the share sheet'}), 'another card is not')
    check(not unpushed_main.about_unpushed({'next': 'the button is not pushed far enough'}), 'a mention in passing is not')


def test_ahead_then_in_sync():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        c = C(t)
        c.root = repo(t)
        queued = []
        old = unpushed_main._add_release
        unpushed_main._add_release = lambda: queued.append(1) or 'V9'
        try:
            eq(unpushed_main.ahead(c.root, 'main'), 0, 'in sync after the push')
            card(c, 'V1')
            check('outcome-V1' not in ids(c), 'in sync: no stale card')
            eq(queued, [], 'in sync: no release queued')

            git(c.root, 'commit', '-q', '--allow-empty', '-m', 'two')
            eq(unpushed_main.ahead(c.root, 'main'), 1, 'main goes ahead')
            card(c, 'V2')
            check('outcome-V2' not in ids(c), 'ahead: the runner queues a release, no card')
            eq(queued, [1], 'ahead: one release queued')
            check(outcome._file(c, 'V2').exists(), 'the card is only hidden while its release is open')
            ids(c)
            eq(queued, [1], 'the open release is not queued again')
            with c.done.open('a', encoding='utf-8') as f:
                f.write('- [x] **V9** Release\n')
            ids(c)
            check(not outcome._file(c, 'V2').exists(), 'its release done: the card is dropped')

            unpushed_main._add_release = lambda: ''
            card(c, 'V3')
            check('outcome-V3' in ids(c), 'no release could be queued: the card stays')
            git(c.root, 'push', '-q', 'origin', 'main')
            check('outcome-V3' not in ids(c), 'main pushed: the card is gone')
        finally:
            unpushed_main._add_release = old


if __name__ == '__main__':
    sys.exit(report([test_rule, test_ahead_then_in_sync]))
