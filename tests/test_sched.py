#!/usr/bin/env python3
"""pick's parts one at a time (C10): `held`, `holds`, `explain`, `choose` and `pick` in sched.py.

    python3 tests/test_sched.py        (no network; a second of git)

test_runner.py and test_plansync.py drive pick whole; this checks that the dry run (`explain`) and the pick
(`choose`) read the same reasons, that neither changes the plan, and that only `pick` blocks a parked task.
"""
from __future__ import annotations

import importlib
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, git, report
from agent_runner import sched as SCHED, state as RS, status as STATUS  # noqa: E402
from _loop_patch import patched as loop_patched

from agent_runner import plan_split
from agent_runner import config as CF, plan as P  # noqa: E402
from agent_runner import sched as S  # noqa: E402

CF.FIXED['merge_ahead'] = False  # F166: no merge built beside a gate here


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                       '- [ ] **T1** one | files: a.py\n'
                                       '- [ ] **T2** two | files: a.py\n'
                                       '- [ ] **T3** three | files: c.py\n'
                                       '- [ ] **L4a** four | files: d.py\n'
                                       '- [ ] **L4b** five\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    return repo


def patched(**vals):
    """Set runner names (in every module that holds them) for a block; give back a function that restores."""
    saved = {k: getattr(SCHED, k) for k in vals}
    RS.share(**vals)
    return lambda: RS.share(**saved)


def test_explain(repo: Path):
    print('explain: every open task\'s reason, the same first reason holds() gives choose()')
    RS.init(repo)
    plan = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
    running = {1: ('T1', 'Next', {'a.py'}, set())}
    why = S.explain(running, {'T3'}, 'main')
    eq(why.get('T1'), ('running', ''), 'the running task')
    eq(why.get('T2'), ('waiting for files', 'a.py held by T1'), 'its file neighbour waits')
    eq(why.get('T3'), ('tried this run', ''), 'a tried one')
    eq((why.get('L4a'), why.get('L4b')), (('free', ''), ('free', '')), 'the rest are free')
    h = S.held(running, 'main')
    eq([t[0] for t in h.todo], ['T1', 'T2', 'T3', 'L4a', 'L4b'], 'held reads the open tasks in order')
    eq(S.holds(h.todo[1], {'T3'}, h), ('clash', h.busy[0]), 'holds names the busy task it clashes with')
    eq(S.holds(h.todo[3], {'T3'}, h), None, 'and None for a free one')
    eq(S.choose(h, {'T3'}, 'main')[0], 'L4a', 'choose takes the first free one')
    eq(S.choose(S.held({1: h.todo[3]}, 'main'), {'T1', 'T2', 'T3'}, 'main'), None,
       "L4a's sibling, naming no files, waits for it")
    out: dict = {}
    eq(SCHED.pick(running, {'T3'}, 'main', why=out), None, 'pick with why picks nothing')
    eq(out, why, 'and fills in what explain gives')
    eq((repo / 'plan/TODO.md').read_text(encoding='utf-8'), plan, 'the plan is untouched')


def test_parked(repo: Path):
    print('pick: a parked task is blocked by pick, the caller, never by choose or explain')
    RS.init(repo)
    blocked: list = []
    restore = patched(parked_attempts=lambda: {'T1': ['wip/T1', 'wip/T1-2', 'wip/T1-3']},
                      block_parked=lambda tid, wips, branch: blocked.append((tid, tuple(wips))) or True)
    try:
        why = S.explain({}, set(), 'main')
        eq(why.get('T1'), ('parked 3 times, needs a person', 'wip/T1, wip/T1-2, wip/T1-3'), 'the dry run says why')
        h = S.held({}, 'main')
        eq(S.parked_now(set(), h), ['T1'], 'parked_now lists it')
        eq(S.parked_now({'T1'}, h), [], 'but not once tried: the first reason wins')
        eq(S.choose(h, set(), 'main')[0], 'T2', 'choose skips it')
        eq(SCHED.pick({}, set(), 'main')[0], 'T2', 'so does a pick that does not claim')
        eq(blocked, [], 'and none of them blocks it')
        eq(SCHED.pick({}, set(), 'main', claim=True)[0], 'T2', 'a claiming pick takes the next')
        eq(blocked, [('T1', ('wip/T1', 'wip/T1-2', 'wip/T1-3'))], 'after blocking the parked one')
    finally:
        restore()


def test_release_taken(tmp: Path):
    print('B107: a release passes over a task taken by hand; one running in a slot still holds it')
    repo = tmp / 'rel'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                       '- [ ] **T3** three | files: c.py\n'
                                       '- [ ] **V1** (alone) Release | after: all\n'  # F130: it runs alone
                                       '- [ ] **T1** one | files: a.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    ls = (repo / 'plan/TODO.md').read_text(encoding='utf-8').splitlines()
    eq('V1' in S.explain({}, set(), 'main'), False, 'untaken, T3 holds the after: all release')
    eq(STATUS.release_line(ls), 'release: V1 Release · waits for 1: T3 three', 'status says it waits (F131: the row)')
    S.SLOTS_DIR.mkdir(parents=True, exist_ok=True)
    git(repo, 'worktree', 'add', '-q', '-b', 'task/T3', str(S.SLOTS_DIR / 'take-T3'))  # `take T3`, no changes
    eq(set(S.taken()), {'T3'}, 'T3 is taken by hand')
    why = S.explain({}, set(), 'main')
    eq(why.get('T3'), ('running', 'taken by hand (`take`)'), 'the taken task')
    eq(why.get('V1'), ('free', 'not waiting on T3 (taken by hand)'), 'the release is free to start, and says why')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'V1', 'choose starts it')
    eq(STATUS.release_line(ls), 'release: V1 Release · next; not waiting on: T3 (taken by hand)',
       "status's release line says so")
    running = {1: ('T1', 'Next', {'a.py'}, set())}
    eq(S.explain(running, set(), 'main').get('V1'),
       ('runs alone', 'T1 is running or waiting to merge in this run'), 'a task in a slot still holds it')
    eq(S.choose(S.held(running, 'main'), set(), 'main'), None, 'and nothing starts')
    h = S.held({}, 'main')
    h = h._replace(away=h.away | {'X9'}, busy=h.busy + [('X9', 'Next', {'z.py'}, set(), {'z.py'})])
    eq(S.holds(next(t for t in h.todo if t[0] == 'V1'), set(), h), None, 'a task claimed by another runner does not hold it either')


def test_release_beside(tmp: Path):
    print('F99: a release starts once what it waits for landed, beside running tasks, and tasks start beside it')
    repo = tmp / 'beside'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                       '- [ ] **V1** Release | after: all\n'
                                       '- [ ] **T1** one | files: a.py\n'
                                       '- [ ] **T2** two | files: b.py\n'
                                       '- [ ] **T3** three | files: c.py\n'
                                       '- [ ] **V2** Release | after: all\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\nmerge_queue = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    running = {1: ('T1', 'Next', {'a.py'}, set()), 2: ('T2', 'Next', {'b.py'}, set())}
    eq(S.explain(running, set(), 'main').get('V1'), ('free', ''), 'the release is free while T1 and T2 run')
    eq('V2' in S.explain(running, set(), 'main'), False, 'one with open tasks ahead of it waits for them to land')
    eq(S.choose(S.held(running, 'main'), set(), 'main')[0], 'V1', 'and a free slot starts it')
    with S.MERGE:  # a merge is landing: the release starts from it, once it has
        eq(S.explain(running, set(), 'main').get('V1'),
           ('waiting for a merge to land', 'a release starts from what has landed'), 'not while a merge lands')
    v = next(t for t in S.held({}, 'main').todo if t[0] == 'V1')
    beside = {**running, 3: v}
    eq(S.explain(beside, set(), 'main').get('T3'), ('free', ''), 'a task is free beside the release')
    eq(S.choose(S.held(beside, 'main'), set(), 'main')[0], 'T3', 'and starts beside it')
    # T1 finished while V1 runs: its merge waits, and the dry run says why
    git(repo, 'branch', 'task/V1')  # as a slot starting V1 makes it
    git(repo, 'checkout', '-q', '-b', 'task/T1')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'T1: a')
    git(repo, 'checkout', '-q', 'main')
    eq(S.explain({2: running[2], 3: v}, set(), 'main').get('T1'), ('finished, waiting to merge', 'V1 is releasing'),
       'a finished task waits to merge while V1 is releasing')
    git(repo, 'branch', '-D', 'task/V1')  # V1 landed: its merge deletes the branch
    eq(S.explain({2: running[2]}, set(), 'main').get('T1'), ('finished, waiting to merge', ''),
       'and merges once it has landed')
    git(repo, 'branch', '-D', 'task/T1')


def test_alone(tmp: Path):
    print('F130: a task tagged (alone) waits for what runs, nothing starts beside it, and a release can carry it')
    repo = tmp / 'alone'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                       '- [ ] **C1** (alone) rewrite it all | files: native/**\n'
                                       '- [ ] **T1** one | files: a.py\n'
                                       '- [ ] **T2** two | files: b.py\n'
                                       '- [ ] **V1** (alone) Release\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    todo = {t[0]: t for t in S.held({}, 'main').todo}
    eq(S.held({}, 'main').alone, frozenset({'C1', 'V1'}), 'the tagged tasks are read')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'C1', 'nothing runs: the alone task starts')
    running = {1: todo['T1']}
    why = S.explain(running, set(), 'main')
    eq(why.get('C1'), ('runs alone', 'T1 is running or waiting to merge in this run'),
       'it waits for a running task, files apart (a whole-directory glob alone would not)')
    eq(why.get('V1'), ('runs alone', 'T1 is running or waiting to merge in this run'), 'so does an alone release')
    eq(why.get('T2'), ('free', ''), 'untagged tasks still start beside T1')
    eq(S.choose(S.held(running, 'main'), set(), 'main')[0], 'T2', 'and the pick skips the alone ones')
    beside = {1: todo['C1']}
    why = S.explain(beside, set(), 'main')
    eq(why.get('T1'), ('runs alone', 'C1 runs alone'), 'nothing starts beside a running alone task')
    eq(why.get('V1'), ('runs alone', 'C1 is running or waiting to merge in this run'), 'not even another alone one')
    eq(S.choose(S.held(beside, 'main'), set(), 'main'), None, 'and the pick starts nothing')
    eq(S.choose(S.held({1: todo['V1']}, 'main'), set(), 'main'), None, 'nothing starts beside an alone release')
    h = S.held({}, 'main')
    h = h._replace(away=h.away | {'X9'}, busy=h.busy + [('X9', 'Next', {'z.py'}, set(), {'z.py'})])
    eq(S.holds(todo['C1'], set(), h), None, 'a task claimed by another runner does not hold it (B107)')
    h = h._replace(busy=h.busy + [('X8', 'Next', set(), set(), set())], away=h.away | {'X8'})
    h = h._replace(alone=h.alone | {'X8'})
    eq((S.holds(todo['C1'], set(), h) or ('',))[0], 'clash', 'but one tagged (alone) itself still holds it')


def test_critical_first(tmp: Path):
    print('B140: a critical task waiting on a merge holds nothing back, and goes first once free')
    repo = tmp / 'crit'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    todo = ('# TODO\n\n### Next\n\n'
            '- [ ] **N1** normal, listed first | files: n.py\n'
            '- [ ] **B1** fix (follow-up, critical) | files: a.py\n'
            '- [ ] **X1** blocker | files: a.py\n'
            '- [ ] **N2** normal too | files: a.py\n')
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    x1 = ('X1', 'Next', {'a.py'}, set())
    eq(S.choose(S.held({1: x1}, 'main'), set(), 'main')[0], 'N1', 'X1 still running: N1 takes the free slot')
    git(repo, 'checkout', '-q', '-b', 'task/X1')  # X1 exited; its branch waits to merge
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'X1: a')
    git(repo, 'checkout', '-q', 'main')
    eq(S.choose(S.held({1: x1}, 'main'), set(), 'main')[0], 'N1', 'in its slot with commits, X1 is still running')
    h = S.held({}, 'main')
    eq(S.choose(h, set(), 'main')[0], 'N1', 'B1 waits on X1\'s merge; N1 takes the free slot meanwhile')
    why = S.explain({}, set(), 'main')
    eq(why.get('B1'), ('waiting for files', 'a.py held by X1'), 'the dry run: B1 waits for X1')
    eq(why.get('N1'), ('free', ''), 'and N1 is free: a critical task holds nothing back')
    # X1's merge lands: a.py and the ticked line on main, its branch deleted
    git(repo, 'merge', '-q', '--no-ff', '-m', 'Merge X1', 'task/X1')
    (repo / 'plan/TODO.md').write_text(todo.replace('[ ] **X1**', '[x] **X1**'), encoding='utf-8')
    git(repo, 'commit', '-qam', 'X1 done')
    git(repo, 'branch', '-D', 'task/X1')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'B1', 'once the merge lands, B1 starts ahead of N1')
    b1 = next(t for t in S.held({}, 'main').todo if t[0] == 'B1')
    eq(S.choose(S.held({1: b1}, 'main'), set(), 'main')[0], 'N1', 'and N1 the one after (N2 waits for B1)')


def test_red_fix_first(tmp: Path):
    print('B1169: a fix for a red main starts at once beside a finished task waiting to merge on the same files')
    repo = tmp / 'redfix'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    todo = ('# TODO\n\n### Next\n\n'
            '- [ ] **B1166** (follow-up, critical) main fails the gate on its own | files: a.py\n'
            '- [ ] **B1164** blocker | files: a.py\n'
            '- [ ] **B9** plain critical (follow-up, critical) | files: a.py\n')
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    b4 = ('B1164', 'Next', {'a.py'}, set())
    eq(S.choose(S.held({1: b4}, 'main'), set(), 'main'), None, 'B1164 still running: the fix waits for its files')
    git(repo, 'checkout', '-q', '-b', 'task/B1164')  # finished: in the merge queue (or its repair)
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'B1164: a')
    git(repo, 'checkout', '-q', 'main')
    h = S.held({}, 'main')
    eq(S.choose(h, set(), 'main')[0], 'B1166', 'the red-main fix starts at once, not after B1164\'s merge')
    eq(S.holds(next(t for t in h.todo if t[0] == 'B9'), set(), h)[0], 'clash', 'a plain critical task still waits')


def test_alone_turn(tmp: Path):
    print('F208: a critical (alone) task gets its turn: only critical tasks start until the running ones have ended')
    repo = tmp / 'turn'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    todo = ('# TODO\n\n### Next\n\n'
            '- [ ] **T1** one | files: a.py\n'
            '- [ ] **T2** two | files: b.py\n'
            '- [ ] **B1** fix (follow-up, critical) | files: c.py\n'
            '- [ ] **C1** (follow-up, critical) (alone) split a.py | files: a.py\n')
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    by = {t[0]: t for t in S.held({}, 'main').todo}

    def first(running: dict, tried=frozenset()) -> str:
        return (S.choose(S.held(running, 'main'), set(tried), 'main') or ('',))[0]
    eq(first({}), 'B1', 'nothing runs: critical tasks, in order')
    one = {1: by['T1']}
    eq(first(one), 'B1', 'a critical task that does not run alone still starts')
    eq(first({**one, 2: by['B1']}), '', 'then no normal one does')
    why = S.explain(one, set(), 'main')
    eq((why['T2'], why['B1']), (('runs alone', 'C1 runs alone next'), ('free', '')), 'the dry run says so')
    eq(first({}, {'B1'}), 'C1', 'the running ones have ended: its turn')
    h = S.held({}, 'main')._replace(waits={'T2': ('X', 1)})
    eq(S.choose(h, {'B1'}, 'main')[0], 'C1', 'ahead of a task that waited for a shared tool')
    eq(first(one, {'B1', 'C1'}), 'T2', 'C1 tried this run holds nothing')
    h = S.held(one, 'main')
    parked = h._replace(parked={'C1': ['wip/C1', 'wip/C1-2', 'wip/C1-3']})
    eq(S.choose(parked, {'B1'}, 'main')[0], 'T2', 'nor one that waits for a person')
    eq(S.choose(h._replace(alone=h.alone | {'T1'}, away=frozenset({'T1'})), {'B1'}, 'main'), None,
       'T1 itself alone and taken by hand: nothing starts beside it, as before')
    eq(S.turn_of(set(), h._replace(alone=h.alone | {'T1'}, away=frozenset({'T1'})), 'main'), '', 'but no turn is kept')
    tool = h._replace(needs={'C1': ['X']})
    with mock.patch.object(S.shared_tools, 'hold', lambda tid, *a: ('X', 'missing') if tid == 'C1' else None):
        eq(S.choose(tool, {'B1'}, 'main')[0], 'T2', 'nor one whose shared tool is missing')
    (repo / 'plan/TODO.md').write_text(todo.replace('(follow-up, critical) (alone)', '(alone)'), encoding='utf-8')
    git(repo, 'commit', '-qam', 'C1 normal')
    eq(first(one, {'B1'}), 'T2', 'an (alone) task that is not critical holds no start')
    (repo / 'plan/TODO.md').write_text(todo.replace(
        'split a.py | files: a.py', 'split a.py | files: a.py | after: T1'), encoding='utf-8')
    git(repo, 'commit', '-qam', 'C1 after T1')
    eq(first(one, {'B1'}), 'T2', 'nor one that still waits for its after:')
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    git(repo, 'commit', '-qam', 'C1 as it was')

    git(repo, 'checkout', '-q', '-b', 'task/T1')  # T1 finished: its branch waits to merge
    (repo / 'a.py').write_text('# a, T1\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'T1: a')
    on = git(repo, 'rev-parse', 'HEAD')
    git(repo, 'checkout', '-q', 'main')
    eq(first({}, {'B1'}), '', 'a task that waits to merge is waited for too')
    M = importlib.import_module('agent_runner.merge')
    with mock.patch.object(M, 'under_way', lambda: [{'on': on, 'tids': ['T1']}]):
        (repo / 'plan/TODO.md').write_text(todo.replace('files: b.py', 'files: a.py'), encoding='utf-8')
        git(repo, 'commit', '-qam', 'T2 on a.py')
        eq(first({}, {'B1'}), '', 'and none starts on top of its merge (F198)')
        eq(first({}, {'B1', 'C1'}), 'T2', 'as it would with no turn kept')
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    git(repo, 'commit', '-qam', 'T2 as it was')
    loop = importlib.import_module('agent_runner.loop')
    (repo / 'a.py').write_text('# edited\n', encoding='utf-8')
    eq(first({}, {'B1'}), 'T2', 'not while edits in the main checkout hold its merge: the run would stand still')
    git(repo, 'add', 'a.py')
    eq(first({}, {'B1'}), 'T2', 'staged ones too')
    git(repo, 'reset', '-q', '--', 'a.py')
    git(repo, 'checkout', '-q', '--', 'a.py')
    with mock.patch.object(loop, 'SWEPT', {'T1'}):
        eq(first({}, {'B1'}), 'T2', 'nor when its merge crashed')
    git(repo, 'worktree', 'add', '-q', str(tmp / 'mine'), 'task/T1')
    eq(first({}, {'B1'}), 'T2', "nor while its branch is out in a person's worktree: no sweep merges it")
    git(repo, 'worktree', 'remove', str(tmp / 'mine'))
    with mock.patch.object(S, 'queued', lambda: {1: ('T1', 'sid', 'usage limit')}):
        eq(first({}, {'B1'}), 'T2', 'nor when its session waits for a usage reset')
    (repo / 'plan/TODO.md').write_text(todo.replace('[ ] **T1**', '[x] **T1**'), encoding='utf-8')
    git(repo, 'commit', '-qam', 'T1 closed')
    eq(first({}, {'B1'}), 'T2', "nor for a closed task's branch, which no run merges")


def test_split_parent_first(tmp: Path):
    print('B185: a task that filed its parts and was then parked goes before them')
    repo = tmp / 'split'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    todo = ('# TODO\n\n### Next\n\n'
            '- [ ] **F2** first part | files: a.py\n'
            '- [ ] **F2a** second part | files: b.py\n'
            '- [ ] **F2a1** third part | files: c.py\n'
            '- [ ] **F20** unrelated | files: d.py\n')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')

    def ids(text: str) -> list[str]:
        (repo / 'plan/TODO.md').write_text(text, encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'plan', '--allow-empty')
        return [t[0] for t in S.tasks('main')]
    (repo / 'plan/TODO.md').write_text(todo, encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    eq(ids(todo), ['F2a1', 'F20'], 'never started: its parts run first, as before')
    git(repo, 'branch', 'wip/F20')
    eq(ids(todo), ['F2a1', 'F20'], "another task's wip branch does not count")
    git(repo, 'branch', 'wip/F2')
    eq(ids(todo), ['F2', 'F20'], 'started and parked: it goes first, all its parts wait')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'F2', 'choose starts it')
    eq(S.choose(S.held({}, 'main'), {'F2'}, 'main')[0], 'F20', 'tried this run, its parts still wait for it')
    eq(ids(todo.replace('[ ] **F2**', '[~] **F2**')), ['F20'], 'blocked too')
    eq(ids(todo.replace('[ ] **F2**', '[~] **F2**').replace('a.py\n', 'a.py\n  - BLOCKED: (after F2a) its data\n', 1)),
       ['F2a1', 'F20'], 'but not blocked after its part')
    eq(ids(todo.replace('files: a.py', 'files: a.py | after: F20').replace('files: d.py', 'files: d.py | after: F2a')),
       ['F2a1'], 'nor waiting on a part through another task')
    eq(ids(todo.replace('first part', 'title (split into F2a)')), ['F2a1', 'F20'], 'a (split into …) parent: parts first')
    eq(ids(todo.replace('### Next', '### Parked').replace('- [ ] **F2a**', '### Next\n\n- [ ] **F2a**')),
       ['F2a1', 'F20'], 'nor one no run starts')
    eq(ids(todo.replace('[ ] **F2**', '[x] **F2**')), ['F2a1', 'F20'], 'landed: the parts run')
    git(repo, 'branch', '-m', 'wip/F2', 'wip/F2-2')
    eq(ids(todo), ['F2', 'F20'], 'a later attempt counts as well')
    git(repo, 'branch', 'wip/F3')
    eq(ids('# TODO\n\n### Next\n\n- [ ] **F2** x | files: a.py | after: F3a\n- [ ] **F2a** x | files: b.py\n'
           '- [ ] **F3** x | files: c.py | after: F2a\n- [ ] **F3a** x | files: d.py\n'), ['F3a'],
       "two parked parents, each after the other's part: not all held for ever")
    git(repo, 'update-ref', 'refs/remotes/origin/wip/F2', 'wip/F2-2')
    git(repo, 'branch', '-D', 'wip/F2-2')
    eq(ids(todo), ['F2', 'F20'], "another machine's parked attempt counts")


def test_split_hold(tmp: Path):
    print('B196: no run starts a task its author is splitting')
    repo = tmp / 'hold'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')

    def plan(by: str) -> None:
        (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                           f'- [ ] **F1** (follow-up, critical) big | files: a.py{by}\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'plan', '--allow-empty')
    now = S.time.time()
    plan(f' | split-by: {plan_split.split_stamp(now)}')
    RS.init(repo)
    h = S.held({}, 'main')
    eq(S.holds(h.todo[0], set(), h), ('split', None), 'held, even a critical one')
    eq(S.choose(h, set(), 'main'), None, 'nothing starts')
    eq(S.explain({}, set(), 'main').get('F1'), ('waiting to be split', 'starts in 5 min if it is not'), 'the dry run says why')
    check(S.splitting(set(), 'main') and not S.splitting({'F1'}, 'main'), 'the run is not idle meanwhile')
    S.SLOTS_DIR.mkdir(parents=True, exist_ok=True)
    git(repo, 'worktree', 'add', '-q', '-b', 'task/F1', str(S.SLOTS_DIR / 'take-F1'))
    eq(S.explain({}, set(), 'main').get('F1'), ('running', 'taken by hand (`take`)'), 'a take starts it now')
    check(not S.splitting(set(), 'main'), 'and it waits for nothing')
    git(repo, 'worktree', 'remove', str(S.SLOTS_DIR / 'take-F1'))
    git(repo, 'branch', '-D', 'task/F1')
    plan(f' | split-by: {plan_split.split_stamp(now - plan_split.SPLIT_HOLD - 1)}')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'F1', 'after 5 minutes a run starts it')
    plan('')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'F1', 'and at once when the hold has ended')


def test_split_side_by_side(tmp: Path):
    print('F199: parts of a split task run side by side when their files do not meet')
    repo = tmp / 'parts'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n'
                                       '- [ ] **P5** all of it (split into P5a, P5b, P5c, P5d, P5e, P5f)\n'
                                       '- [ ] **P5a** one | files: a.py, S.md\n'
                                       '- [ ] **P5b** two | files: b.py, S.md\n'
                                       '- [ ] **P5c** shares | files: a.py, c.py\n'
                                       '- [ ] **P5d** no files\n'
                                       '- [ ] **P5e** waits | files: e.py | after: P5a\n'
                                       '- [ ] **P5f** six | files: f.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n'
                                      'shared_files = ["S.md"]\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    todo = {t[0]: t for t in S.tasks('main')}
    check('P5e' not in todo, 'a part after: an open one is not up')
    a = S.choose(S.held({}, 'main'), set(), 'main')
    eq(a[0], 'P5a', 'the first part starts')
    sib = ('waiting for a sibling', 'P5a')
    why = S.explain({1: a}, set(), 'main')
    eq((why['P5b'], why['P5c'], why['P5d']), (('free', ''), sib, sib),
       'a disjoint part is free; one on its file and one naming no files wait')
    eq(S.choose(S.held({1: a}, 'main'), set(), 'main')[0], 'P5b', 'and it starts beside it')
    d = todo['P5d']
    eq(S.explain({1: d}, set(), 'main')['P5a'], ('waiting for a sibling', 'P5d'), 'nothing starts beside one naming none')
    e = ('P5e', 'Next', {'e.py'}, {'P5a'})
    eq((S.clash(a, e, set()), S.clash(e, a, set())), (True, True), 'an after: pair stays apart, either way round')
    f = todo['P5f']
    eq((S.clash(a, f, set()), S.clash(f, a, set())), (False, False), 'disjoint parts do not clash, either way round')
    for kin in (('P5', 'Next', {'z.py'}, set()), ('P5a1', 'Next', {'z.py'}, set())):
        eq((S.clash(a, kin, set()), S.clash(kin, a, set())), (True, True), f'a task and its own part stay apart: {kin[0]}')
    eq(S.clash(f, ('P5x', '', {'t.py'}, set(), set()), set()), True, 'a busy line naming none waits, whatever it touched')
    git(repo, 'checkout', '-q', '-b', 'task/P5a')
    (repo / 'a.py').write_text('1\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'P5a')
    git(repo, 'checkout', '-q', 'main')
    why = S.explain({}, set(), 'main')
    eq((why['P5b'], why['P5c'], why['P5d']), (('free', ''), sib, sib), 'the same while it waits to merge')


def test_unchecked_globs():
    """B990: a CONFIRM's whole-directory guess holds no bug task; a named file does, until the ask is 24h old."""
    import datetime as dt
    now = dt.datetime.now().strftime('%Y-%m-%d %H:%M')
    ls = ['- [~] **F543** x | files: dir/**, tests/t.py BLOCKED: CONFIRM: check it (asked ' + now + ')',
          '- [~] **F544** y | files: old.py BLOCKED: CONFIRM: check it (asked 2020-01-01 10:00)']
    todo = [('B987', '', {'dir/**'}, set()), ('B988', '', {'tests/t.py'}, set()), ('B989', '', {'old.py'}, set())]
    got = S.unchecked_holds(ls, todo)
    check('B987' not in got, 'B990 a dir glob holds nothing', got)
    eq(got.get('B988'), 'F543', 'B990 a named file holds')
    check('B989' not in got, 'B990 a CONFIRM over 24h old holds nothing', got)
    why = 'waits for your check on F543'
    check(why in S._unchecked_why('F543'), 'B990 status words', S._unchecked_why('F543'))


def test_agent_held(tmp: Path):
    print('B764c: while [run] agent is wrong the run stays up and starts nothing; fixed, it starts with no restart')
    import argparse
    import datetime as dt
    from agent_runner import agent_hold, loop, merge, merge_health_tick as merge_health, settings_live, state
    (tmp / 'held').mkdir()
    repo = make_repo(tmp / 'held')
    good, late, local = repo / 'my-claude', repo / 'late-claude', repo / 'runner.local.toml'
    good.write_text('#!/bin/sh\n', encoding='utf-8')
    good.chmod(0o755)

    def agent(v: str) -> None:
        local.write_text(f"[run]\nagent = '{v}'\n", encoding='utf-8')

    def run_of(v: str):
        agent_hold.SAID[0] = ''
        agent(v)
        CF._LIVE.clear()
        CF._cfg.cache_clear()
        RS.init(repo)
        settings_live.start()
        return loop.Run(argparse.Namespace(force=False, model=None), 1, True, 'main', 'm', 30, 600, 5)

    started, resumed, said, fixes = [], [], [], []

    def start(n, task, *a, **kw):
        started.append((task[0], S.C.run['agent']))
        return 1, 'sid', 0

    def resume(n, tid, *a, **kw):
        resumed.append(tid)

    def tick(run):
        agent_hold.tick(run)
        run.slot(1)
        return run.end()

    with mock.patch.object(merge_health, 'tick', lambda *a, **k: None), \
            mock.patch.object(settings_live, 'SETTINGS_STILL', 0), mock.patch.object(loop, 'start', start), \
            mock.patch.object(loop, 'resume', resume), mock.patch.object(state, 'log', lambda m, *a, **k: said.append(m)), \
            mock.patch.object(loop, 'MUX', mock.Mock(panes=lambda: {})), mock.patch.object(loop, 'capped', lambda *a: None), \
            mock.patch.object(loop, 'api_down', lambda s: False), mock.patch.object(loop, 'unlogged', lambda *a: False), \
            mock.patch.object(loop, 'ask_stop', lambda w: None), mock.patch.object(loop, 'stopping', lambda: False), \
            mock.patch.object(loop, 'queue_cut_off', lambda *a: {}), mock.patch.object(merge, 'fix_session', lambda *a: fixes.append(a) or 0):
        run = run_of('pi')
        eq([tick(run) for _ in range(3)], [None] * 3, 'a run up on a removed agent stays up, `once` too')
        eq((started, len([m for m in said if 'No agent session starts' in m])), ([], 1), 'starts nothing, and says why once')
        check('set it to "claude"' in said[0], 'with the fix', said)
        agent('my-claude')
        tick(run)
        eq(started, [('T1', 'my-claude')], 'fixed in the file: the next tick starts the task on it')

        for bad in ('pi', 'nosuchagent'):
            started.clear()
            run = run_of('my-claude')
            agent(bad)
            tick(run)
            eq((started, S.C.run['agent'], run.tried), ([], 'my-claude', set()),
               f'{bad} saved under a run that keeps its own: nothing starts on that one either')
            agent('my-claude')
            tick(run)
            eq(started, [('T1', 'my-claude')], 'and it starts once fixed')

        started.clear()
        run = run_of('my-claude')
        agent('late-claude')
        tick(run)
        tick(run)
        eq(started, [], 'a program that is not there')
        late.write_text('#!/bin/sh\n', encoding='utf-8')
        late.chmod(0o755)
        tick(run)
        eq(started, [('T1', 'late-claude')], 'installed: the task starts on it, not on the one the run kept')

        run = run_of('pi')
        run.waiting = {1: ('T3', 'sid', 'cut off')}
        tick(run)
        eq((resumed, 1 in run.waiting), ([], True), 'a cut-off session waits to resume')
        agent('my-claude')
        tick(run)
        eq((resumed, run.waiting), (['T3'], {}), 'and resumes')

        run = run_of('pi')
        gone = {'T1': 'change'}
        with loop_patched(halt_requests=lambda: gone, halt_answer=lambda *a: None, queued=lambda: {},
                     discard_task=lambda *a: [], end_orphans=lambda: None), mock.patch.object(loop.plat, 'terminate', lambda p: None), \
                mock.patch.object(loop.plat, 'alive', lambda p: False):
            started.clear()
            procs, running = {1: (1, 'sid', 0)}, {1: ('T1', 'Next', {'a.py'}, set())}
            loop.halts(procs, running, {1: dt.datetime.min}, {'T1'}, 'main', 'm', 30, 1)
            eq((started, procs), ([], {}), 'a changed task is stopped, and does not start again yet')

        seen = []

        def step():
            seen.append(merge.fixer('T3', 'p', repo, 'fix', 'fix the conflicts'))
            return None

        def nap(s):
            eq((fixes, seen), ([], []), 'a fix session: none starts, and its merge waits')
            agent('my-claude')
            settings_live.take(run)

        with mock.patch.object(agent_hold, 'time', mock.Mock(sleep=nap)):
            eq(agent_hold.once_right('T3', step, lambda: False), None, 'the merge goes on')
        eq((len(fixes), seen), (1, [(0, '')]), 'with its fix session, once fixed')
        run = run_of('pi')
        with mock.patch.object(state, 'stopping', lambda: True):
            eq(agent_hold.once_right('T3', step, lambda: False), False, 'a stop leaves the branch for the next run')
        eq(agent_hold.once_right('T3', step, lambda: True), False, 'and a drop ends the wait')
        eq(len(fixes), 1, 'no session in either')
    CF._LIVE.clear()
    CF._cfg.cache_clear()


def test_auto_retry(repo: Path):
    print('F815: an idle run starts a parked task again by itself, once per park, then blocks it on a person')
    RS.init(repo)
    parks: dict = {'T1': ['wip/T1']}
    blocked: list = []
    restore = patched(parked_attempts=lambda: {k: list(v) for k, v in parks.items()},
                      block_parked=lambda tid, wips, branch: blocked.append(tid) or True,
                      parked_reasons=lambda tid: [f'{parks[tid][-1]}: tests fail after the merge'])
    S.AUTO_RETRIED.clear()
    try:
        tried = {'T1', 'T3'}
        eq(S.auto_retry(tried, 'main'), 'T1', 'idle with a parked tried task: it starts again')
        has = S.auto_retry_line('T1')
        check('tests fail after the merge' in has, 'its brief carries the gate failure', has)
        eq(S.auto_retry(tried, 'main'), None, 'not twice for the same park')
        parks['T1'].append('wip/T1-2')
        eq(S.auto_retry(tried, 'main'), 'T1', 'a second failure: one more try, a fresh park')
        parks['T1'].append('wip/T1-3')
        eq(S.auto_retry(tried, 'main'), None, 'parked PARK_LIMIT times: no more tries')
        eq((blocked, tried), (['T1'], {'T3'}), 'blocked on a person and out of tried: the run is not Stalled on it')
        eq(S.auto_retry({'T3'}, 'main'), None, 'a tried task never parked is not started again')
    finally:
        restore()
        S.AUTO_RETRIED.clear()
        RS.C.notes('auto-retry.json').unlink(missing_ok=True)


def test_auto_retry_real(repo: Path):
    print('T160: real parked branches and ledger lines: retried by itself twice, then blocked on a person in the plan')
    RS.init(repo)
    S.AUTO_RETRIED.clear()
    led = RS.C.notes('ledger.md')
    old = led.read_text(encoding='utf-8') if led.exists() else None
    made: list = []

    def park(name: str, why: str):
        git(repo, 'branch', name, 'main')
        made.append(name)
        with led.open('a', encoding='utf-8') as f:
            f.write(f'- T3: not merged, parked as {name} — {why}\n')
    try:
        park('wip/T3', 'tests fail after the merge: test_c')
        eq(S.parked_attempts().get('T3'), ['wip/T3'], 'the real wip branch counts as a failed merge')
        tried = {'T3'}
        eq(S.auto_retry(tried, 'main'), 'T3', 'idle: the parked task starts again by itself')
        check('test_c' in S.auto_retry_line('T3'), 'its brief says why the merge failed', S.auto_retry_line('T3'))
        eq(S.auto_retry({'T3'}, 'main'), None, 'not twice for the same park')
        park('wip/T3-2', 'conflict in c.py')
        eq(S.auto_retry({'T3'}, 'main'), 'T3', 'failed again: one more try')
        check('c.py' in S.auto_retry_line('T3'), 'the newest failure in the brief', S.auto_retry_line('T3'))
        park('wip/T3-3', 'tests fail again')
        tried = {'T3'}
        eq(S.auto_retry(tried, 'main'), None, 'third park: no more tries')
        todo = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
        line = next(l for l in todo.splitlines() if '**T3**' in l)
        check('DECIDE: T3 failed its merge 3 times' in line, 'the plan blocks T3 on a person, committed', line)
        eq(git(repo, 'status', '--porcelain', '--', 'plan/TODO.md').strip(), '', 'the block is committed')
        eq(S.parked_attempts().get('T3'), None, 'the attempts asked about no longer count')
    finally:
        for b in made:
            git(repo, 'branch', '-q', '-D', b)
        if old is None:
            led.unlink(missing_ok=True)
        else:
            led.write_text(old, encoding='utf-8')
        S.AUTO_RETRIED.clear()
        RS.C.notes('auto-retry.json').unlink(missing_ok=True)


def test_followups(tmp: Path):
    print('F872: [run] followups = "ask" holds the low follow-ups; "auto" (the default) starts them')
    repo = tmp / 'fu'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Follow-ups\n\n'
                                       '- [ ] **F1** (follow-up, low) small | files: a.py\n'
                                       '- [ ] **F2** (follow-up, normal) usual | files: b.py\n'
                                       '- [ ] **F3** (follow-up, high) urgent | files: c.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    eq(RS.C.run.get('followups'), 'auto', 'the default is auto')
    eq(S.explain({}, set(), 'main').get('F1'), ('free', ''), 'auto: a low follow-up is free')
    RS.C.run['followups'] = 'ask'
    try:
        h = S.held({}, 'main')
        eq(h.low_held, frozenset({'F1'}), 'ask: only the low one is held')
        eq(S.holds(h.todo[0], set(), h), ('followup', None), 'holds says why')
        why = S.explain({}, set(), 'main')
        eq(why['F1'][0], 'a low follow-up held for you', 'explain names it')
        eq((why['F2'], why['F3']), (('free', ''), ('free', '')), 'normal and high ones start as today')
        eq(S.choose(h, {'F2', 'F3'}, 'main'), None, 'choose never takes the held one')
        eq(S.parked_now(set(), h), [], 'and it is not a parked task for Needs you')
    finally:
        RS.C.run['followups'] = 'auto'


def test_leftover_take(tmp: Path):
    print('B1328b: a leftover take worktree (detached, clean, no commits, no task branch) is released; real takes kept')
    repo = tmp / 'left'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **T1** one | files: a.py\n'
                                       '- [ ] **T2** two | files: b.py\n- [ ] **T3** three | files: c.py\n'
                                       '- [ ] **T4** four | files: d.py\n- [ ] **T5** five | files: e.py\n',
                                       encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    RS.init(repo)
    S.SLOTS_DIR.mkdir(parents=True, exist_ok=True)
    for t in ('T1', 'T2', 'T3', 'T4'):
        git(repo, 'worktree', 'add', '-q', '--detach', str(S.SLOTS_DIR / f'take-{t}'))
    (S.SLOTS_DIR / 'take-T2/new.py').write_text('x\n', encoding='utf-8')  # edits: a person at work
    git(S.SLOTS_DIR / 'take-T3', 'commit', '-q', '--allow-empty', '-m', 'mine')  # a commit of its own
    git(repo, 'worktree', 'add', '-q', '-b', 'task/T5', str(S.SLOTS_DIR / 'take-T5'))  # on task/T5
    halt = P.channel(RS.C, 'halt')
    halt.mkdir(parents=True, exist_ok=True)
    (halt / 'T4.json').write_text('{"how": "take"}', encoding='utf-8')  # take_back still waits for the run
    for t in ('T1', 'T2', 'T3', 'T4', 'T5'):
        os.utime(S.SLOTS_DIR / f'take-{t}', (1, 1))  # older than a take under way
    eq(set(S.taken()), {'T2', 'T3', 'T4', 'T5'}, 'the leftover T1 is no claim; the others are kept')
    eq((S.SLOTS_DIR / 'take-T1').exists(), False, 'its worktree is removed')
    eq(S.choose(S.held({}, 'main'), set(), 'main')[0], 'T1', 'and T1 can start')


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['CLAUDE_CONFIG_DIR'] = tmp
        repo = make_repo(Path(tmp))
        return report([lambda: test_explain(repo), lambda: test_parked(repo), lambda: test_auto_retry(repo), lambda: test_auto_retry_real(repo),
                       lambda: test_release_taken(Path(tmp)), lambda: test_release_beside(Path(tmp)),
                       lambda: test_alone(Path(tmp)), lambda: test_critical_first(Path(tmp)), lambda: test_red_fix_first(Path(tmp)),
                       lambda: test_alone_turn(Path(tmp)),
                       lambda: test_split_parent_first(Path(tmp)),
                       lambda: test_split_hold(Path(tmp)), lambda: test_split_side_by_side(Path(tmp)),
                       lambda: test_agent_held(Path(tmp)), lambda: test_followups(Path(tmp)), test_unchecked_globs,
                       lambda: test_leftover_take(Path(tmp))])


if __name__ == '__main__':
    sys.exit(main())
