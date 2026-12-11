#!/usr/bin/env python3
"""F597: a blocked task waits on a reply on a GitHub issue or pull request (`reply:owner/repo#N`), with a fake gh.

    python3 tests/test_until_reply.py        (a temp repo, a few seconds)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import plan as P, until as U, until_reply as UR, until_watch as W  # noqa: E402
from agent_runner import state as state_m
from agent_runner import land, state as S  # noqa: E402

PLAN = '''# TODO

### Next

- [~] **T1** one BLOCKED: (until reply:acme/tool#4) wait for their answer
- [ ] **T2** open
'''

ISSUE = {'number': 4}
COMMENTS: list[dict] = []
PUSHED: list[str] = []


def fake_gh(args):
    path = args[-1]
    if path == 'user' or args[1] == 'user':
        return 0, 'us\n'
    if path.endswith('/issues/4'):
        return 0, json.dumps(ISSUE)
    if '/issues/4/comments' in path:
        return 0, json.dumps(COMMENTS)
    if '/pulls/4/reviews' in path:
        return 0, '[]'
    return 1, 'Not Found'


def comment(who: str, at: str, body: str) -> dict:
    return {'user': {'login': who}, 'created_at': at, 'body': body}


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    (repo / 'plan').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan/TODO.md').write_text(PLAN, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def test_read():
    print('reply:OWNER/REPO#N is a check; anything else is refused')
    eq(U.problem('reply:acme/tool#4'), '', 'taken')
    for bad in ('reply:', 'reply:acme/tool', 'reply:acme#4', 'reply:acme/tool#x', 'reply:acme/tool#4; true'):
        check(U.problem(bad), f'refused: {bad!r}')
    eq(U.label('reply:acme/tool#4'), 'a reply on acme/tool#4', 'what the screens call it')


def test_reply(repo: Path):
    print('an old or own comment does not reopen the task; a new one by someone else does, with its words')
    COMMENTS[:] = [comment('them', '2020-01-01T00:00:00Z', 'an old comment')]
    since = 1_700_000_000.0  # 2023-11-14
    eq(UR.run('acme/tool#4', now=since)[0], U.NOT_YET, 'the wait begins: an old comment does not count')
    COMMENTS.append(comment('us', '2024-01-01T00:00:00Z', 'our own nudge'))
    eq(UR.run('acme/tool#4')[0], U.NOT_YET, 'our own comment does not count')
    eq(W.round_('main', run=U.run), [], 'a round reopens nothing yet')
    eq(P.lines(repo / 'plan/TODO.md')[4][:7], '- [~] *', 'still blocked')
    COMMENTS.append(comment('alice', '2024-02-01T00:00:00Z', 'Fixed in\nv2, thanks'))
    eq(W.round_('main', run=U.run), ['T1'], 'a reply by someone else reopens it')
    line = P.lines(repo / 'plan/TODO.md')[4]
    check(line.startswith('- [ ] **T1**'), 'T1 is open again')
    has(line, 'alice: Fixed in v2, thanks', 'the reply goes with the task as a note')
    eq(len(PUSHED), 1, 'one push')
    has(PUSHED[0], 'alice: Fixed in v2', 'the push says the reply')
    eq(UR._read(None), {}, 'the kept state is dropped once reopened')


def test_merge():
    print('a pull request merged after the wait began passes it')
    ISSUE['pull_request'] = {'merged_at': None}
    COMMENTS[:] = []
    eq(UR.run('acme/tool#4', now=1_700_000_000.0)[0], U.NOT_YET, 'not merged yet')
    ISSUE['pull_request'] = {'merged_at': '2024-03-01T00:00:00Z'}
    state, said = UR.run('acme/tool#4')
    eq(state, U.PASSED, 'merged passes')
    has(said, 'merged', 'and says so')
    UR.forget(['reply:acme/tool#4'])
    ISSUE.pop('pull_request')


def test_cannot():
    print('an issue gh cannot read is CANNOT, not a pass')
    state, said = UR.run('acme/other#9')
    eq(state, U.CANNOT, 'cannot run')
    has(said, 'Not Found', 'with what gh said')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    repo = make_repo(tmp)
    state_m.init(repo)
    UR.gh = fake_gh
    UR.push = lambda line, c=None: PUSHED.append(line)
    return report([test_read, lambda: test_reply(repo), test_merge, test_cannot])


if __name__ == '__main__':
    sys.exit(main())
