#!/usr/bin/env python3
"""F780: a task whose session left its work uncommitted goes back in the pool up to `[run] retries` times, its brief
names the leftover branch, and after the last retry it is blocked under Needs you.

    python3 tests/test_leftover_retry.py        (no network; a few seconds of git)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import leftover_retry as R, plan as P  # noqa: E402
from agent_runner import state as state_m

TODO = 'plan/TODO.md'


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / TODO).write_text('# TODO\n\n### Next\n\n- [ ] **R1** look | files: a.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\nretries = 2\n',
                                      encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def test_retries(repo: Path) -> None:
    print('nothing saved: no retry; saved: two retries, then a person')
    eq(R.limit(), 2, 'retries read from runner.toml')
    eq(R.again('R1', ''), False, 'nothing saved: no retry')
    eq(R.brief_line('R1'), '', 'no leftover: no brief line')
    git(repo, 'branch', 'leftover/R1', 'main')
    git(repo, 'branch', 'leftover/R1-2', 'main')
    has(R.brief_line('R1'), 'leftover/R1-2', 'the brief names the newest leftover')
    eq(R.again('R1', 'leftover/R1'), True, 'first retry')
    eq(R.again('R1', 'leftover/R1-2'), True, 'second retry')
    R.tick('main')
    check('R1' in P.open_ids(P.lines(repo / TODO)) and not P.asks(repo / TODO), 'not blocked while retries remain')
    eq(R.again('R1', 'leftover/R1-3'), False, 'past the last: no retry')
    R.tick('main')
    a = [x for x in P.asks(repo / TODO) if x[1] == 'R1']
    eq([x[0] for x in a], ['DECIDE'], 'blocked under Needs you')
    has(str(a), 'saved', 'it names the saved work')
    check('leftover/' not in str(a) and 'R1' not in str(a[0][3]), 'B1298b: no branch names or ids in the line')
    eq(git(repo, 'status', '--porcelain', '--', TODO), '', 'committed')
    eq(R._read(), {'R1': {'runs': 2, 'saved': 'leftover/R1-3', 'asked': True}}, 'the record is kept as asked')
    eq(R.retrying('R1'), False, 'an asked task is not on a retry')


def test_with_no_commits(repo: Path) -> None:
    print('B1117: retries = 2 gives two retries (3 sessions) before no_commits blocks; the brief takes wip/<ID>')
    from agent_runner import no_commits as N
    (repo / TODO).write_text('# TODO\n\n### Next\n\n- [ ] **R2** look | files: b.py\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'plan R2')  # B1298a: a subject starting 'R2' would read as R2's work landed
    git(repo, 'branch', 'wip/R2', 'main')
    # session 1 ends with no commits; the runner saved its work on wip/R2 (loop: again, then merge_in's ended)
    eq(R.again('R2', 'wip/R2'), True, 'session 1: retry 1')
    N.ended('R2', 'left work', 'main')
    eq(N.stuck('main'), {}, 'after session 1: not stuck')
    has(R.brief_line('R2'), 'wip/R2', 'retry 1 brief starts from wip/R2')
    eq(R.again('R2', 'wip/R2-2'), True, 'session 2: retry 2')
    N.ended('R2', 'left work', 'main')
    eq(N.stuck('main'), {}, 'after session 2 (retry 2 of 2 pending): no_commits does not block')
    eq(R.again('R2', 'wip/R2-3'), False, 'session 3: past the last retry')
    N.ended('R2', 'left work', 'main')
    R.tick('main')
    a = [x for x in P.asks(repo / TODO) if x[1] == 'R2']
    eq([x[0] for x in a], ['DECIDE'], 'leftover_retry blocks it')
    has(str(a), 'saved work', "leftover_retry's own DECIDE shows")


def _task(repo: Path, tid: str) -> None:
    with open(repo / TODO, 'a', encoding='utf-8') as f:
        f.write(f'- [ ] **{tid}** look | files: {tid.lower()}.py\n')
    git(repo, 'commit', '-qam', f'plan {tid}')


def _land(repo: Path, tid: str, files: dict[str, str]) -> None:
    for name, text in files.items():
        (repo / name).write_text(text, encoding='utf-8')
    git(repo, 'add', *files)
    git(repo, 'commit', '-qm', f'{tid} the work')


def _saved_branch(repo: Path, ref: str, files: dict[str, str]) -> None:
    git(repo, 'checkout', '-q', '-b', ref, 'main')
    for name, text in files.items():
        (repo / name).write_text(text, encoding='utf-8')
    git(repo, 'add', *files)
    git(repo, 'commit', '-qm', f'saved {ref}')
    git(repo, 'checkout', '-q', 'main')


def _past_retries(tid: str, ref: str) -> None:
    for _ in range(R.limit()):
        R.again(tid, ref)
    eq(R.again(tid, ref), False, f'{tid}: past the last retry')


def test_queued(repo: Path) -> None:
    print('B1298a: a task whose work waits in the merge queue is not asked about')
    from agent_runner import plansync, state as S
    _task(repo, 'R3')
    _saved_branch(repo, 'leftover/R3', {'r3.py': 'x\n'})
    _past_retries('R3', 'leftover/R3')
    (plansync.ticks(S.C) / 'R3').touch()
    R.tick('main')
    eq([x for x in P.asks(repo / TODO) if x[1] == 'R3'], [], 'no question while it is in the merge queue')
    check('R3' in R._read(), 'the record waits for the landing')
    _land(repo, 'R3', {'r3.py': 'x\n'})
    R.tick('main')
    check('R3' not in P.open_ids(P.lines(repo / TODO)), 'landed: ticked')
    eq([x for x in P.asks(repo / TODO) if x[1] == 'R3'], [], 'still no question')
    check('leftover/R3' not in (repo / TODO).read_text(encoding='utf-8'), 'saved work that landed: no follow-up')
    check(not (plansync.ticks(S.C) / 'R3').exists(), 'its pending tick is cleared')
    eq(R._read().get('R3'), None, 'the record is cleared')


def test_lands_after_ask(repo: Path) -> None:
    print('B1298a: a landing settles the question already asked')
    _task(repo, 'R4')
    _saved_branch(repo, 'leftover/R4', {'r4.py': 'y\n'})
    _past_retries('R4', 'leftover/R4')
    R.tick('main')
    eq([x[0] for x in P.asks(repo / TODO) if x[1] == 'R4'], ['DECIDE'], 'asked first')
    _land(repo, 'R4', {'r4.py': 'y\n'})
    R.tick('main')
    eq([x for x in P.asks(repo / TODO) if x[1] == 'R4'], [], 'the question is gone')
    check('R4' not in P.open_ids(P.lines(repo / TODO)), 'and the task is ticked')
    eq(git(repo, 'status', '--porcelain', '--', TODO), '', 'committed')


def test_beyond(repo: Path) -> None:
    print('B1298a: saved work beyond what landed becomes a follow-up naming its branch, not a question')
    _task(repo, 'R5')
    _saved_branch(repo, 'leftover/R5', {'r5.py': 'z\n', 'extra.py': 'more\n'})
    _past_retries('R5', 'leftover/R5')
    R.tick('main')
    _land(repo, 'R5', {'r5.py': 'z\n'})
    R.tick('main')
    todo = (repo / TODO).read_text(encoding='utf-8')
    check('R5' not in P.open_ids(P.lines(repo / TODO)), 'R5 ticked')
    has(todo, 'leftover/R5', 'a follow-up names the saved branch')
    has(todo, 'the rest of R5', 'and says whose work it is')
    eq([x for x in P.asks(repo / TODO) if x[1] == 'R5'], [], 'no question')
    eq(git(repo, 'status', '--porcelain', '--', TODO), '', 'committed')


def test_explains(repo: Path) -> None:
    print('B1298b: the question explains itself, and each answer does what it says')
    import json
    from agent_runner import plan_drop  # noqa: F401
    from agent_runner.asks import ask_file
    from agent_runner import state as S
    for tid, answer in (('R16', 'Pick up from the saved work'), ('R17', 'Start over'), ('R18', 'Drop the job')):
        with open(repo / TODO, 'a', encoding='utf-8') as f:
            f.write(f'- [ ] **{tid}** Make the export button work | files: {tid.lower()}.py\n')
        git(repo, 'commit', '-qam', f'plan {tid}')
        _saved_branch(repo, f'leftover/{tid}', {f'{tid.lower()}.py': 'a\nb\nc\n'})
        with open(S.C.notes('events.jsonl'), 'a', encoding='utf-8') as f:
            for i in range(3):
                f.write(json.dumps({'kind': 'started', 'id': tid}) + '\n')
                f.write(json.dumps({'kind': 'finished', 'id': tid, 'summary': f'ran out of time {i}'}) + '\n')
        _past_retries(tid, f'leftover/{tid}')
        R.tick('main')
        a = [x for x in P.asks(repo / TODO) if x[1] == tid]
        eq([x[0] for x in a], ['DECIDE'], f'{tid}: asked')
        line = a[0][3] if a else ''
        has(line, 'Make the export button work', f'{tid}: the question says what the job is')
        check(tid not in line and 'leftover/' not in line, f'{tid}: no id or branch in the question: {line!r}')
        d = json.loads(ask_file(tid, S.C).read_text(encoding='utf-8'))
        eq([o['name'] for o in d['options']], list(R.ANSWERS), f'{tid}: three answers')
        check(all(o.get('plus') and o.get('minus') for o in d['options']) and d['options'][0].get('rec'),
              f'{tid}: each has a plus and a minus; the first is recommended')
        txt = json.dumps(d)
        has(txt, 'What the job is for: Make the export button work', f'{tid}: what the job is for')
        has(txt, 'ran 3 times', f'{tid}: how many tries')
        has(txt, 'ran out of time 2', f'{tid}: why each session ended')
        has(txt, '1 file changed, 3 lines added', f'{tid}: how much is saved')
        check(tid not in d['summary'] and 'leftover/' not in txt, f'{tid}: no ids or branch names in the card')
        P.unblock(tid, f'you said: {answer}', todo=repo / TODO)
        git(repo, 'commit', '-qam', f'answer {tid}')
        R.tick('main')
    has(R.brief_line('R16'), 'Start from it', 'Pick up: the brief starts from the saved work')
    has(R.brief_line('R17'), 'do not use it', 'Start over: the brief leaves the saved work aside')
    check('R17' in P.open_ids(P.lines(repo / TODO)) and 'R16' in P.open_ids(P.lines(repo / TODO)), 'both open again')
    check('R18' not in P.open_ids(P.lines(repo / TODO)), 'Drop the job: dropped')
    eq(R.chosen('x — you said: don\'t drop it'), '', 'a negated drop is not a drop')
    eq(R.chosen('x — you said: Start over'), R.FRESH, 'an answer by its name')
    eq(R._plain('Finish B803a from leftover/B803a-2'), 'Finish from the saved work', 'no ids or branches')
    eq(git(repo, 'status', '--porcelain', '--', TODO), '', 'committed')


def test_other_landing(repo: Path) -> None:
    print('B1311: saved work on files another task landed on later: the follow-up names that task, filed low')
    _task(repo, 'R7')
    _task(repo, 'R8')
    _saved_branch(repo, 'leftover/R7-2', {'r7.py': 'a\n', 'shared.py': 'limits mine\n'})
    _past_retries('R7', 'leftover/R7-2')
    R.tick('main')
    _land(repo, 'R8', {'shared.py': 'limits its own way\n'})
    sha = git(repo, 'rev-parse', '--short', 'HEAD')
    _land(repo, 'R7', {'r7.py': 'a\n'})
    R.tick('main')
    line = [x for x in (repo / TODO).read_text(encoding='utf-8').splitlines() if 'the rest of R7' in x]
    eq(len(line), 1, 'one follow-up for R7')
    has(line[0], 'R8', 'it names the task that landed on the same files')
    has(line[0], sha, 'and its commit')
    has(line[0], 'no change', 'and says to end with no change when that covers it')
    has(line[0], '(follow-up, low)', 'filed low')
    has(line[0], 'leftover/R7-2', 'the branch is named, never deleted')
    check(git(repo, 'rev-parse', '--verify', '-q', 'leftover/R7-2') != '', 'branch kept')


def test_no_other_landing(repo: Path) -> None:
    print('B1311: no later landing on its files: the follow-up is as before, normal')
    _task(repo, 'R9')
    _saved_branch(repo, 'leftover/R9', {'r9.py': 'b\n', 'r9x.py': 'more\n'})
    _past_retries('R9', 'leftover/R9')
    R.tick('main')
    _land(repo, 'R9', {'r9.py': 'b\n'})
    R.tick('main')
    line = [x for x in (repo / TODO).read_text(encoding='utf-8').splitlines() if 'the rest of R9' in x]
    eq(len(line), 1, 'one follow-up for R9')
    has(line[0], '(follow-up, normal)', 'filed normal')
    check('landed on' not in line[0], 'names no other task')


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        repo = make_repo(Path(td).resolve())
        state_m.init(repo)
        return report([lambda: test_retries(repo), lambda: test_with_no_commits(repo), lambda: test_queued(repo),
                       lambda: test_lands_after_ask(repo), lambda: test_beyond(repo), lambda: test_explains(repo),
                       lambda: test_other_landing(repo), lambda: test_no_other_landing(repo)])


if __name__ == '__main__':
    sys.exit(main())
