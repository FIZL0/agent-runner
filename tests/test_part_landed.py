"""B980: the Needs you card of a task landed as part says what landed and gives its three fixes as buttons."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, has, report

from agent_runner import state as state_m  # noqa: E402
from test_runner import make_repo  # noqa: E402


def test_part_files_rest(tmp: Path):
    print('part landed: an open task with nothing filed gets the rest filed as a task, and is ticked (B1046)')
    from agent_runner import part_landed, plan as P, state as S
    from agent_runner.done_writeup import writeup_file
    (tmp / 'rest').mkdir()
    repo = make_repo(tmp / 'rest')
    state_m.init(repo)
    writeup_file(S.C, 'T2').write_text('printed the first page; the second is left\n', encoding='utf-8')
    (repo / 'b.py').write_text('# b, half printed\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'T2 print the first page')
    eq(part_landed.after_part('T2', 'main'), 'filed T2a', 'the rest is filed as a split of the task')
    text = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
    line = next((l for l in text.splitlines() if '**T2a**' in l), '')
    has(line, r'the printer: the rest of T2', 'the follow-up says it is the rest of the task')
    has(line, r'printed the first page; the second is left', "with the session's last summary")
    has(line, r'\| files: b\.py', "and the task's files")
    check('T2' not in P.open_ids(P.lines(S.C.todo)) and 'DECIDE' not in text, 'the original is ticked, nobody asked')
    check('T2a' in P.open_ids(P.lines(S.C.todo)), 'the rest stays open')
    eq(git(repo, 'status', '--porcelain', '--', 'plan'), '', 'committed')


def test_rest_whole_title(tmp: Path):
    print('part landed: the rest keeps the whole first sentence of a long title, and says what is left (B1298c)')
    from agent_runner import part_landed, state as S
    from agent_runner.done_writeup import writeup_file
    (tmp / 'long').mkdir()
    repo = make_repo(tmp / 'long')
    state_m.init(repo)
    todo = repo / 'plan/TODO.md'
    first = ('One registration following 20 very large sources can take the push lock for minutes '
             'while it copies every object over')
    todo.write_text(todo.read_text(encoding='utf-8').replace('**T2** the printer |', f'**T2** {first}. Then more words here. |'),
                    encoding='utf-8')
    writeup_file(S.C, 'T2').write_text('split the copy; the lock release is left\n', encoding='utf-8')
    text = part_landed.rest_text('T2', S.C.todo)
    has(text, rf'^{first}: the rest of T2', 'the whole first sentence, not cut mid-way')
    check('…' not in text and 'Then more words' not in text, 'no cut, no second sentence')
    has(text, r'left to do, from its last session: split the copy; the lock release is left', 'what is left in plain words')


def test_part_card(tmp: Path):
    print('part landed: no text for the rest: the card says what landed and offers File the rest / Start again / Tick')
    from agent_runner import part_landed, need_detail
    repo = make_repo(tmp)
    state_m.init(repo)
    todo = repo / 'plan/TODO.md'
    todo.write_text(todo.read_text(encoding='utf-8').replace('**T2** the printer |', '**T2** |'), encoding='utf-8')
    git(repo, 'commit', '-qam', 'plan: T2 untitled')
    (repo / 'b.py').write_text('# b, half printed\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'T2 set up the printer')
    (repo / 'b.py').write_text('# b, half printed!\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'T2 print the first page')
    eq(part_landed.after_part('T2', 'main'), 'blocked', 'an open task with nothing filed for the rest asks a person')
    text = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
    line = next(l for l in text.splitlines() if '**T2**' in l)
    has(line, r'DECIDE: T2 landed only part of its work \(what landed: set up the printer; print the first page\), and nothing is filed for what it left undone',
        'plain words: the task by its title, what landed and what was left')
    check('plan unblock' not in line and '`' not in line, 'it names no command')
    from agent_runner import plan as P, state as S
    row = next(a for a in P.asks(S.C.todo, all=True) if a[1] == 'T2')
    eq(row[0], 'DECIDE', 'a choice under Needs you')
    opts, q = need_detail.decide_options('T2', row[3], need_detail.task_lines().get('T2', ''))
    eq([o['name'] for o in opts], ['File the rest as a task', 'Start it again', 'Tick it done'], 'its three fixes as buttons')
    eq([o['rec'] for o in opts], [True, False, False], 'filing the rest is the recommended one')
    check('[' not in q, 'the bracket is off the question')
    eq(git(repo, 'status', '--porcelain', '--', 'plan/TODO.md'), '', 'committed')


def test_spec_only(tmp: Path):
    print('part landed: a complete SPEC.md with no open questions is the spec step done, not a Needs you card')
    from agent_runner import part_landed
    (tmp / 'spec').mkdir()
    repo = make_repo(tmp / 'spec')
    state_m.init(repo)
    (repo / 'SPEC.md').write_text('# Printer\n\nPrint pages.\n\n## Open questions\n\nNone.\n', encoding='utf-8')
    git(repo, 'add', 'SPEC.md')
    git(repo, 'commit', '-qm', 'T2 spec the printer')
    eq(part_landed.after_part('T2', 'main'), 'spec', 'the task continues to its build')
    line = next(l for l in (repo / 'plan/TODO.md').read_text(encoding='utf-8').splitlines() if '**T2**' in l)
    check(line.startswith('- [ ]') and 'DECIDE' not in line, 'still open, not blocked')
    check(part_landed.open_questions('## Open questions\n- which paper?\n'), 'a listed question is open')


def main() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        tmp = Path(t)
        os.environ['CLAUDE_CONFIG_DIR'] = str(tmp)
        return report([lambda: test_part_files_rest(tmp), lambda: test_rest_whole_title(tmp), lambda: test_part_card(tmp), lambda: test_spec_only(tmp)])


if __name__ == '__main__':
    sys.exit(main())
