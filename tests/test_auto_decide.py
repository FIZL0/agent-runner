#!/usr/bin/env python3
"""F834, F838: a DECIDE past `decide_default_after` takes its recommended answer (never a release, a delete), and
can be undone; same-text questions show as one.

    python3 tests/test_auto_decide.py        (a temp repo, a second)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import plan as P, state as state_m  # noqa: E402
from agent_runner import auto_decide as AD  # noqa: E402

PLAN = '''# TODO

### Next

- [~] **T1** old BLOCKED: DECIDE: Rework how ticks work? [Yes, plan it as its own task / No, drop the idea (recommended)] (asked 2020-01-01 10:00)
- [~] **T2** new BLOCKED: DECIDE: Drop the old page? [Yes / No, keep it (recommended)] (asked 2999-01-01 10:00)
- [~] **T3** builds BLOCKED: DECIDE: Which look? [Build the full one (recommended) / Small] (asked 2020-01-01 10:00)
- [~] **T4** none BLOCKED: DECIDE: Which colour? [Red / Blue] (asked 2020-01-01 10:00)
- [~] **T5** rel BLOCKED: DECIDE: Cut the release now? [Yes (recommended) / Later] (asked 2020-01-01 10:00)
- [~] **V6** ship BLOCKED: DECIDE: Go ahead? [Yes (recommended) / No] (asked 2020-01-01 10:00)
- [~] **T7** gone BLOCKED: DECIDE: Old logs? [Delete them (recommended) / Keep] (asked 2020-01-01 10:00)
- [~] **T8** twin BLOCKED: DECIDE: Which PS2 game first? [Jak (recommended) / Ratchet] (asked 2999-01-01 10:00)
- [~] **T9** twin2 BLOCKED: DECIDE: Which PS2 game first?? [Jak / Ratchet] (asked 2999-01-02 10:00)
'''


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


def boxes(todo) -> dict[str, str]:
    return {t: b for _, b, t, _, _ in P.iter_tasks(P.lines(todo))}


def test_words():
    print('only an answer that closes or re-queues is taken')
    check(AD.only_closes('No, drop the idea (recommended)'), 'drop')
    check(AD.only_closes('Not now, try again later'), 're-queue')
    check(not AD.only_closes('Build the full one'), 'build waits')
    check(not AD.only_closes('Yes, plan it as its own task'), 'new work waits')
    check(not AD.only_closes('Keep it, but delete the old page'), 'a delete after a keep waits')
    check(not AD.only_closes('No, rewrite it instead'), 'a rewrite waits')


def test_round(repo: Path):
    print('F838: a recommended DECIDE past the wait is taken with an undoable note; a release, a delete, never')
    todo = repo / 'plan/TODO.md'
    eq(AD.round_(todo), ['T1', 'T3'], 'the old recommended ones, a build too')
    b = boxes(todo)
    eq((b['T1'], b['T2'], b['T3'], b['T4']), (' ', '~', ' ', '~'), 'T1, T3 open; new and no-pick ones still ask')
    eq((b['T5'], b['V6'], b['T7']), ('~', '~', '~'), 'a release question, a release task and a delete stay')
    has(todo.read_text(encoding='utf-8'), 'Build the full one', 'reopened with its recommended answer')
    eq(AD.due(todo, wait=0), [], 'decide_default_after = 0 is off')
    text = todo.read_text(encoding='utf-8')
    has(text, 'No, drop the idea', 'the answer is noted')
    has(text, 'undo-taken T1', 'the note says how to undo')
    has(AD.undo('T1', todo), 'asks again', 'undo')
    eq(boxes(todo)['T1'], '~', 'asked again')
    check('T1' in {a[1] for a in P.asks(todo)}, 'back under Needs you')
    has(todo.read_text(encoding='utf-8'), '(asked 2020-01-01 10:00)', 'with its first date')
    eq(AD.round_(todo), [], 'an undone one is never taken again')


def test_same(repo: Path):
    print('F838: two same-text questions show as one, and one answer answers both')
    from agent_runner import same_asks
    todo = repo / 'plan/TODO.md'
    rows = same_asks.fold(P.asks(todo))
    ids = [r[1] for r in rows]
    check('T8' in ids and 'T9' not in ids, 'T9 folded into T8')
    has(next(r[3] for r in rows if r[1] == 'T8'), 'also asked by T9', 'the kept one names the other')
    eq(same_asks.twins('T8', todo), ['T9'], 'twins')
    P._answer('T8', 'Jak', todo)
    b = boxes(todo)
    eq((b['T8'], b['T9']), (' ', ' '), 'both reopened')


def test_since():
    print('F838: since tells once that the run went with the recommendation')
    from agent_runner import status
    got = status.since_event({'time': '2020-01-01T10:00:00', 'kind': AD.EV_DECIDED, 'id': 'T3',
                              'answer': 'Build the full one'}, {'T3': 'builds'})
    check('went with the recommendation on builds: Build the full one (undo: plan undo-taken T3)' in got[2], 'line')


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    repo = make_repo(tmp)
    state_m.init(repo)
    return report([test_words, lambda: test_round(repo), lambda: test_same(repo), test_since])


if __name__ == '__main__':
    sys.exit(main())
