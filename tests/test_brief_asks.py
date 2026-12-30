#!/usr/bin/env python3
"""F156: what an agent asks of a person is one short sentence, and the steps go in <notes>/asks/ID.json.

    python3 tests/test_brief_asks.py        (no network; a few seconds, mostly git)
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, git, has, report, run

from agent_runner import plan_drop
from agent_runner import asks as A  # noqa: E402
from agent_runner import plan as P  # noqa: E402
from agent_runner import brief as B, state as S  # noqa: E402
from agent_runner.config import cfg  # noqa: E402


def make(t: Path, n: int = 4):
    root = t / 'proj'
    root.mkdir()
    git(root, 'init', '-q')
    (root / 'runner.toml').write_text('[run]\nremote = false\n[git]\npush = false\n', encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'start')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
    for i in range(1, n + 1):
        kind = 'K' if i == n else 'F'
        check(run(root, 'plan', 'add', kind, f'job {i} of {"abcdefgh"[i]} | files: {i}.py', env=env).returncode == 0, f'added {kind}')
    S.init(root)
    return root, env


def put(root: Path, tid: str) -> Path:
    """Task `tid`'s ask file, with a picture."""
    f = root / '.runner' / 'asks' / f'{tid}.json'
    (f.parent / tid).mkdir(parents=True, exist_ok=True)
    (f.parent / tid / '1.png').write_bytes(b'x')
    f.write_text(json.dumps({'steps': ['Press Save']}), encoding='utf-8')
    return f


def there(f: Path) -> tuple[bool, bool]:
    return f.exists(), f.with_suffix('').exists()


def test_brief(root: Path) -> None:
    print('the brief says it in each place')
    for tid in ('F1', 'K1'):
        p = B.prompt_for(tid, 1, 1, root, 'main')
        has(p, r'then one short sentence, at most about 100 characters, and the link', f'{tid}: the CONFIRM/DECIDE/BLOCKED rule')
        has(p, r'what you recommend, one short sentence>"` \(the rest in the ask file\)', f'{tid}: run ask')
        has(p, r'a judgment call\. What you do hand over, write in short steps', f'{tid}: the verify-before-asking rule')
        has(p, re.escape(f'the ask file {root / ".runner" / "asks" / f"{tid}.json"}, as JSON: {{"summary"'), f'{tid}: where the ask file goes')
        for k in ('"where"', '"steps"', '"expect"', '"shots"', '"caption"', 'One action per step', 'no file names or code',
                  f'put under {root / ".runner" / "asks" / tid}/', 'no secrets or tokens'):
            check(k in p, f'{tid}: {k}', p)
        for k in ('the steps, links, commands and inputs they have to do in that file', '"text", "link", "cmd", "on"',
                  'Never tell the person to run a script', 'put no secret in the file',
                  f'{root / ".runner" / "asks" / f"{tid}.env"}'):
            check(k in p, f'{tid}: BLOCKED steps: {k}', p)
        for k in ('A `DECIDE:` is one question', 'instead of holding it up? [Yes (recommended) / No]`, before any link',
                  '"options": [{"name": "Full", "rec": true}, {"name": "Small"}] in the ask file', 'With `ask` use the ask file'):
            check(k in p, f'{tid}: DECIDE options: {k}', p)
        check('wizard' not in p, f'{tid}: no wizard', p)
        for k in ('shots takes pictures and .mp4 or .webm videos', '50 MB each', 'attached there or given as a link',
                  'never as an address to type or a hand-written /concept/ page'):  # B839
            check(k in p, f'{tid}: videos in shots: {k}', p)
    check('that takes more than one question' in B.SHEET_PROMPT, 'a pick sheet is for more than one question')
    eq(p.count('{path}') + p.count('{{'), 0, 'nothing left unfilled')


def test_worktree(root: Path, t: Path) -> None:
    print('from a slot\'s worktree the ask file is the main checkout\'s')
    wt = t / 's1'
    git(root, 'worktree', 'add', '-q', '-b', 'task/F1', str(wt))
    p = B.prompt_for('F1', 1, 1, wt, 'main')
    check(str(root / '.runner' / 'asks' / 'F1.json') in p, 'the brief names the main checkout\'s folder')
    f = put(root, 'F1')
    eq(A.ask_file('F1', cfg(wt)), f, 'and done there reads the same one')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(wt)}
    r = run(wt, 'done', 'F1', 'F1: part', '--no-test', '--blocked', 'CONFIRM: ' + 'look at it ' * 30, env=env)
    check(r.returncode == 0 and 'ask file' not in r.stdout, 'a long line with its file: blocked, no note', r.stdout + r.stderr)
    eq(there(f), (True, True), 'done --blocked keeps the file just written')
    r = run(wt, 'plan', 'confirm', 'F1', 'it worked', env=env)
    check(r.returncode == 0, 'answered from the worktree', r.stdout + r.stderr)
    eq(there(f), (False, False), 'the main checkout\'s file and pictures go')
    git(root, 'worktree', 'remove', '--force', str(wt))


def test_long_line(root: Path, env: dict) -> None:
    print('done --blocked says once that a long line has no ask file, and blocks all the same')
    done = lambda tid, why, *more: run(root, 'done', tid, f'{tid}: x', '--no-test', '--blocked', why, *more, env=env)  # noqa: E731
    f = root / '.runner' / 'asks' / 'F1.json'
    r = done('F1', 'DECIDE: ' + 'x' * 107 + ' [' + 'a' * 26 + ' (recommended) / ' + 'b' * 40 + ']')  # F840a: with options
    eq((r.returncode, r.stdout.count(str(f))), (0, 1), '201 characters: said once, naming the file')
    has(r.stdout, r'(?m)^blocked F1$', 'and blocked')
    r = done('F1', 'DECIDE: ' + 'y' * 107 + ' [' + 'a' * 26 + ' (recommended) / ' + 'b' * 40 + ']')
    check(r.returncode == 0 and str(f) not in r.stdout, 'blocked again: not said twice', r.stdout)
    put(root, 'F1')
    done('F1', 'DECIDE: one? [Yes (recommended) / No]')
    eq(there(f), (True, True), 'a file written since the last block is the new ask\'s')
    done('F1', 'DECIDE: two? [Yes (recommended) / No]')
    eq(there(f), (False, False), 'the same file again is an old ask\'s: gone')
    run(root, 'plan', 'confirm', 'F1', 'yes', env=env)
    r = done('F1', 'DECIDE: ' + 'x' * 106 + ' [' + 'a' * 26 + ' (recommended) / ' + 'b' * 40 + ']')
    check(r.returncode == 0 and 'ask file' not in r.stdout, '200 characters: nothing said', r.stdout)
    r = done('F2', 'waits for F3 ' * 20, '--after', 'F3')
    check(r.returncode == 0 and 'ask file' not in r.stdout, 'a wait on a task, not a person: nothing said', r.stdout)


def test_clear(root: Path) -> None:
    print('the ask file goes when the item is answered, dropped or blocks again')
    todo = S.C.todo
    for what, do in (('confirm', lambda: P.confirm('F3', 'yes', todo=todo)),
                     ('change', lambda: P.change('F3', 'other', todo=todo)),
                     ('unblock', lambda: P.unblock('F3', todo=todo)),
                     ('blocks again', lambda: P.block('F3', 'DECIDE: a new one?', todo=todo)),
                     ('drop', lambda: plan_drop.drop('F3', 'no', todo=todo))):
        f = put(root, 'F3')
        other = put(root, 'F33')
        P.block('F3', 'DECIDE: this?', todo=todo, keep_ask=True)
        eq(there(f), (True, True), f'{what}: kept while it waits')
        do()
        eq(there(f), (False, False), f'{what}: gone')
        eq(there(other), (True, True), f'{what}: another task\'s stays')
    f = put(root, 'F2')
    P.unblock('F2', todo=todo)
    f = put(root, 'F2')
    P.block('F2', 'CONFIRM: see it', todo=todo, keep_ask=True)
    P.block('F2', 'fix first', todo=todo, after=['F1'])
    eq(there(f), (True, True), 'waiting on a task first: the same ask comes back, with its file')
    scratch = root.parent / 'scratch.md'
    scratch.write_text(todo.read_text(encoding='utf-8'), encoding='utf-8')
    P.unblock('F2', todo=scratch)
    eq(there(f), (True, True), 'a change to a scratch copy of the plan touches no ask file')
    A.clear_ask('..', todo)
    check((root / '.runner').is_dir() and f.exists(), 'an odd id clears nothing')


def test_ask(root: Path) -> None:
    print('`run ask` blocks keep the file too')
    tid = P.add('F', 'pick a colour', todo=S.C.todo)
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'plan')
    f = put(root, tid)
    mark = S.C.notes(f'{tid}.ask')
    mark.write_text(json.dumps({'sid': 's', 'question': 'Which?', 'blocked': False}), encoding='utf-8')
    A.block_asks('main')
    check(json.loads(mark.read_text(encoding='utf-8'))['blocked'], 'blocked by the run')
    check(any(a[1] == tid for a in P.asks(S.C.todo)), 'under Needs you')
    eq(there(f), (True, True), 'with its ask file')


def parked(root: Path, what: str) -> tuple[str, Path]:
    """A task whose session ran `run ask`, between park_asked and block_asks."""
    tid = P.add('F', what, todo=S.C.todo)
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', f'plan {tid}')
    git(root, 'branch', f'asked/{tid}')
    mark = S.C.notes(f'{tid}.ask')
    mark.write_text(json.dumps({'sid': 's', 'question': 'Which colour for the header, red or blue? https://x.test/p',
                                'slot': 1, 'dirty': False, 'blocked': False}), encoding='utf-8')
    return tid, mark


def asks_of(tid: str) -> list:
    return [a for a in P.asks(S.C.todo, all=True) if a[1] == tid]


def test_tell(root: Path, env: dict) -> None:
    print('B767: plan tell on a task no slot runs says what it asks, or how to note it')
    todo = Path(S.C.todo)
    tid, _ = parked(root, 'header colour')
    before = todo.read_text(encoding='utf-8')
    has(run(root, 'plan', tid, env=env).stdout, rf'{tid} asks the person .*Which colour', 'plan ID shows it')
    r = run(root, 'plan', 'tell', tid, "it's red", env=env)
    check(r.returncode == 1, 'asked, block not committed: it fails')
    has(r.stderr, 'asks the person: Which colour for the header, red or blue', 'with the question')
    said = re.escape(__import__('shlex').quote("it's red"))
    has(r.stderr, rf'plan confirm {tid} {said}`', 'the exact confirm')
    has(r.stderr, rf'plan change {tid} {said}`', 'the exact change')
    check('plan note' not in r.stderr, 'no note: it would not answer the question')
    eq(todo.read_text(encoding='utf-8'), before, 'nothing is answered')
    with mock.patch.object(P, 'tell', lambda *a: (None, 'asked the run')):
        eq((P._tell(S.C, [tid, 'red']), P._tell(S.C, ['F99', 'red'])), (1, 0), 'no answer in time: an asked task fails, another waits')
    A.block_asks('main')
    check(asks_of(tid), 'now blocked')
    r = run(root, 'plan', 'tell', tid, 'red', env=env)
    has(r.stderr, rf'(?s)asks the person: Which colour.*plan confirm {tid} red`', 'blocked: the same')
    eq(len(asks_of(tid)), 1, 'and still asked')
    idle = P.add('F', 'an idle job', todo=todo)
    r = run(root, 'plan', 'tell', idle, 'use a table', env=env)
    has(r.stderr, rf"{idle} is not running.*plan note {idle} TEXT`", 'idle: the note')
    check('confirm' not in r.stderr, 'and no answer')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'idle')


def test_answer_parked(root: Path, env: dict) -> None:
    print('B767: confirm and change between park_asked and block_asks settle the ask')
    from agent_runner import slots
    for verb, words, note in (('confirm', 'red', r'your answer \(DECIDE Which colour for the header, red or blue\?\): red'),
                              ('change', 'use green', r'you said, on DECIDE Which colour .*: do this instead: use green')):
        tid, mark = parked(root, f'{verb} the header')
        f = put(root, tid)
        eq(slots.asked(tid), {}, 'not answered: no slot resumes it')
        r = run(root, 'plan', verb, tid, words, env=env)
        check(r.returncode == 0, f'{verb} works before the block', r.stderr)
        check(re.search(rf'- \[ \] \*\*{tid}\*\* .*{note}', Path(S.C.todo).read_text(encoding='utf-8')), 'open, with the answer noted')
        eq(there(f), (False, False), 'its ask file is gone')
        A.block_asks('main')
        eq(asks_of(tid), [], 'block_asks never files it after')
        check(words in P.last_answer(tid, todo=S.C.todo, about=slots.asked(tid).get('question', '')), 'its session gets the answer')
        eq(slots.asked(tid).get('sid'), 's', 'the next start resumes the session')
        tried = {tid, 'F1'}
        A.block_asks('main', tried)
        eq((tried, A.answered_asks()), ({'F1'}, set()), 'the run tries it again, once')
        opened = mock.Mock()
        opened.open.return_value = 42
        with mock.patch.multiple(slots, MUX=opened, move_transcript=lambda sid, d: True, on_harness=lambda m: False,
                                 HARNESS=mock.Mock(find_transcript=lambda sid: None), slot_header=lambda n, t: (None, 0)):
            got = slots.answer_ask(1, tid, root, slots.asked(tid), 'opus', 30)
        eq(got, (42, 's', 0), 'its session resumes')
        check(words in opened.open.call_args.args[2] and opened.open.call_args.kwargs.get('resume'), 'with the answer', opened.open.call_args)
        mark.unlink()
    print('... and when the block is in the plan but not marked')
    tid, mark = parked(root, 'half blocked')
    P.block(tid, 'DECIDE: Which colour for the header, red or blue?', todo=S.C.todo, after=[], keep_ask=True)
    check(run(root, 'plan', 'confirm', tid, 'blue', env=env).returncode == 0, 'confirmed')
    A.block_asks('main')
    eq(asks_of(tid), [], 'nothing is left under Needs you')
    mark.unlink()
    print('... a confirm under way holds the block')
    from agent_runner import plat, plansync
    tid, mark = parked(root, 'raced')
    lock = plat.lock(plansync._lock_path(S.C))
    A.block_asks('main')
    eq(asks_of(tid), [], 'not blocked beside it')
    lock.close()
    A.block_asks('main')
    eq(len(asks_of(tid)), 1, 'blocked on the next tick')
    scratch = root.parent / 'other.md'
    tid, mark = parked(root, 'a copy')
    scratch.write_text(Path(S.C.todo).read_text(encoding='utf-8'), encoding='utf-8')
    try:
        P.confirm(tid, 'x', todo=scratch)
        check(False, 'a scratch copy of the plan answers no ask')
    except SystemExit:
        check(True, 'a scratch copy of the plan answers no ask')


def test_guides() -> None:
    from agent_runner import guide
    for text in (guide.control_topic('queue'), guide.topic('needs')):
        has(text, r'(?s)decides something in a chat, re-read the tasks it is about.*Settle any that asks exactly that', 'the guide says it')


def test_decide_reads_alone(root: Path) -> None:
    print('B809a: the control brief and the task brief say a DECIDE reads alone')
    from agent_runner import guide
    for name, text in (('control', guide.CONTROL), ('task', B.prompt_for('F1', 1, 1, root, 'main'))):
        flat = ' '.join(text.split())
        for k in ('read days later by someone who has not seen the chat',
                  'name the project, the thing and the problem in plain words',
                  'never "this", "it", "like this" or "What should I do?"', 'what happens', 'clear without the chat',
                  'never a bare task id (say what it is, the id in brackets at most)',
                  'two choices crossed in one bracket are two', 'about a page, always its link',
                  '`DECIDE: Should tasks added after an automatic release is queued go in the next release, '
                  'instead of holding it up? [Yes (recommended) / No]`'):
            check(k in flat, f'{name}: {k}', flat)
        check('Which look?' not in flat, f'{name}: no example that breaks the rule')


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t).resolve()
        root, env = make(t)
        test_brief(root)
        test_worktree(root, t)
        test_long_line(root, env)
        test_clear(root)
        test_ask(root)
        test_tell(root, env)
        test_answer_parked(root, env)
        test_guides()
        test_decide_reads_alone(root)
    return report([])


if __name__ == '__main__':
    raise SystemExit(main())
