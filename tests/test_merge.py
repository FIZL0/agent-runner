#!/usr/bin/env python3
"""merge_batch's three steps one at a time (C8): `batch_build`, `batch_test` and `batch_land` in merge.py.

    python3 tests/test_merge.py        (no network; a second or two of git)

test_runner.py drives merge_batch whole; this checks each step's answers (None, BATCH_RETRY or why) and the
turn state it leaves for the next step, in a throwaway repo with the gate, repairs and landing stubbed.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import sys
import time
import tempfile
from pathlib import Path

from _check import check, eq, git, report

from agent_runner import config as CF, join, land, merge, sched, slots, state  # noqa: E402
from agent_runner import state as m_state  # noqa: E402
from _names import N, share, value  # noqa: E402
from agent_runner import merge as M  # noqa: E402
from agent_runner import gated_moves as GM  # noqa: E402

CF.FIXED['merge_ahead'] = False  # F166: no merge built beside a gate here


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'proj'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **B1** one | files: b1.py\n'
                                       '- [ ] **B2** two | files: b2.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    for tid in ('B1', 'B2'):
        git(repo, 'checkout', '-q', '-b', f'task/{tid}')
        (repo / f'{tid.lower()}.py').write_text(f'# {tid}\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', f'{tid}: {tid.lower()}')
        git(repo, 'checkout', '-q', 'main')
    return repo


def turn(d: Path, tid: str = 'B1', solo: bool = True) -> M.BatchTurn:
    return M.BatchTurn(tid, 'main', d, solo, set(), False, False)


def patched(**vals):
    """Set runner names (in every module that holds them) for a block; give back a function that restores."""
    saved = {k: value(k) for k in vals}
    share(**vals)
    return lambda: share(**saved)


def test_build(repo: Path):
    print('batch_build: the merge of task/<tid>, with riders unless solo, on the branch head')
    state.init(repo)
    d = slots.worktree('merge', 'main')
    head = git(repo, 'rev-parse', 'main')
    restore = patched(log=lambda *a, **k: None)
    try:
        t = turn(d)
        eq(M.batch_build(t), None, 'built: nothing to say')
        eq(t.base, head, 't.base is the branch head it was built on')
        eq(t.riders, [], 'solo: no riders')
        eq(git(d, 'rev-parse', 'HEAD'), t.merged, 't.merged is the merge commit in the merge worktree')
        files = git(d, 'ls-tree', '--name-only', t.merged).split()
        check('b1.py' in files and 'b2.py' not in files, 'task/B1 is in it, task/B2 is not', files)
        join.WAITING.add('B2')
        try:
            t = turn(d, solo=False)
            eq(M.batch_build(t), None, 'a batch builds too')
            eq(t.riders, ['B2'], 'the waiting B2 rides along')
            files = git(d, 'ls-tree', '--name-only', t.merged).split()
            check('b1.py' in files and 'b2.py' in files, 'both tasks are in the merge', files)
        finally:
            join.WAITING.discard('B2')
        t = turn(d)
        t.repairs = ['0' * 40]
        eq(M.batch_build(t), None, 'a repair that no longer applies does not stop the build')
        eq(t.repairs, [], 'it is dropped: the merge is tested without it')
    finally:
        restore()
        git(d, 'checkout', '-q', '--detach')


def test_test(repo: Path):
    print('batch_test: the gate, the split of a failing batch and one repair per base')
    state.init(repo)
    d = slots.worktree('merge', 'main')
    gates, repairs = [], []
    t = turn(d)
    assert M.batch_build(t) is None
    restore = patched(log=lambda *a, **k: None, note=lambda *a, **k: None, gated=lambda tid: True,
                      tested=lambda tid, d, base, tids: (gates.append(tids), 'the tests fail')[1],
                      repair_retest=lambda *a, **k: (repairs.append(a), None, None, [])[1:])
    try:
        N.untestable = lambda f: True  # what B1's own `done` tested is the merged code: no gate again
        eq(M.batch_test(t), None, 'gated by `done` on the same code: it may land')
        eq(gates, [], 'and the gate did not run')
        N.untestable = UNTESTABLE
        N.gated = lambda tid: False
        merged = t.merged
        eq(M.batch_test(t), None, 'the gate fails, the repair session fixes it: it may land')
        eq((len(gates), len(repairs)), (1, 1), 'one gate run, one repair session')
        check(t.solo and t.repaired_on == t.base, 'it goes on alone, the repair counted on this base')
        eq(t.merged, merged, 'the repair committed nothing (a flake): t.merged stays')
        eq(M.batch_test(t), 'the tests fail', 'failing again on the same base: no second repair, the why')
        eq(len(repairs), 1, 'still one repair session')

        merge.FAILED['B1'] = ['test_x']
        N.blame = lambda tids, d, base, names, *_: ['B2']
        t = turn(d, solo=False)
        t.base, t.merged, t.riders = git(d, 'rev-parse', 'HEAD'), git(d, 'rev-parse', 'HEAD'), ['B2']
        try:
            eq(M.batch_test(t) is M.BATCH_RETRY, True, 'a batch that blame splits: build again')
            check('B2' in merge.ALONE and not t.solo, 'B2 merges in a turn of its own; B1 may still batch')
        finally:
            merge.ALONE.discard('B2')
        blamed = []
        N.blame = lambda tids, d, base, names, *_: (blamed.append(names), [])[1]
        merge.FAILED['B1'] = ['test_x']
        repair_merges, state.C.run['repair_merges'] = state.C.run['repair_merges'], False
        t = turn(d, solo=False)
        t.base, t.merged, t.riders = git(d, 'rev-parse', 'HEAD'), git(d, 'rev-parse', 'HEAD'), ['B2']
        eq(M.batch_test(t) is M.BATCH_RETRY, True, 'a failing batch nobody is blamed for: build again')
        eq(blamed, [['test_x']], 'blame ran on the failing tests and named nobody')
        check(t.solo and t.repairs == [], 'B1 again alone, without repairs')
        state.C.run['repair_merges'] = repair_merges
    finally:
        restore()
        N.untestable, N.blame = UNTESTABLE, BLAME
        merge.FAILED.pop('B1', None)
        git(d, 'checkout', '-q', '--detach')


def test_land(repo: Path):
    print('batch_land: catch up, land, record every task of the turn in LANDED')
    state.init(repo)
    d = slots.worktree('merge', 'main')
    lands = []
    restore = patched(caught_up=lambda tid, branch, d, base, merged, tids: None,
                      land=lambda tid, branch, merged: (lands.append(merged), 'conflict')[1])
    try:
        t = turn(d)
        t.base, t.merged, t.riders = 'b0', 'm0', ['B2']
        eq(M.batch_land(t) is M.BATCH_RETRY, True, 'not caught up with the branch: build again')
        eq(lands, [], 'and nothing landed')
        N.caught_up = lambda tid, branch, d, base, merged, tids: ('b1', 'm1')
        eq(M.batch_land(t) is M.BATCH_RETRY, True, 'lost a race to land: build again')
        eq((t.base, t.merged, lands), ('b1', 'm1', ['m1']), 'it landed the caught-up merge')
        eq(M.batch_land(t, last=True), 'conflict', 'on the last try the race is the why')
        N.land = lambda tid, branch, merged: None
        eq(M.batch_land(t), None, 'landed')
        eq((join.LANDED.get('B1'), join.LANDED.get('B2')), (('b1', 'm1'), ('b1', 'm1')), 'B1 and its rider in LANDED')
    finally:
        restore()
        join.LANDED.pop('B1', None)
        join.LANDED.pop('B2', None)


def test_release_holds(repo: Path):
    print('F99: while a release is busy every other merge waits, and goes through once it has landed')
    import threading
    state.init(repo)
    todo = repo / 'plan/TODO.md'
    text = todo.read_text(encoding='utf-8')
    todo.write_text(text + '- [ ] **V1** Release | after: all\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'plan: V1')
    git(repo, 'branch', 'task/V1')  # V1 started in a slot
    from unittest import mock
    from agent_runner import merge_run
    old_path = mock.patch.object(merge_run, 'on', lambda: False)  # F767d: the hold is the old path's
    old_path.start()
    built, said = [], []
    restore = patched(log=lambda msg, *a, **k: said.append(msg), note=lambda *a, **k: None,
                      fix_ahead=lambda tid, branch: None, research_held=lambda tid, branch: None,
                      merge_batch=lambda tid, branch, **k: (built.append(tid), 'stubbed')[1], RELEASE_POLL=0.05)
    try:
        eq(M.releasing('B1', 'main'), 'V1', 'V1 is releasing')
        eq(M.releasing('V1', 'main'), '', "a release's own merge is never held")
        eq(M.merge('V1', 'main'), 'stubbed', 'so V1 merges at once')
        built.clear()
        out = []
        th = threading.Thread(target=lambda: out.append(M.merge('B1', 'main')), daemon=True)
        th.start()
        th.join(0.5)
        check(th.is_alive() and built == [], 'B1 waits: no merge built while V1 is busy', built)
        check(any('B1: waits to merge: V1 is releasing' in m for m in said), 'the log says why', said)
        git(repo, 'branch', '-D', 'task/V1')  # V1 landed: its merge deletes the branch
        th.join(10)
        eq((th.is_alive(), built, out), (False, ['B1'], ['stubbed']), 'once V1 landed, B1 merges')
        eq(M.releases({'B1', 'V1', 'V12'}), {'V1', 'V12'}, 'releases never ride in a batch, nor take riders')
    finally:
        old_path.stop()
        restore()
        if git(repo, 'branch', '--list', 'task/V1'):
            git(repo, 'branch', '-D', 'task/V1')
        todo.write_text(text, encoding='utf-8')
        git(repo, 'commit', '-qam', 'plan: no V1')


UNTESTABLE, BLAME = M.untestable, M.blame


def test_foreign_folder(repo: Path, tmp: Path):
    print('BUG2: a merge folder made from a second clone is added again from this repo, and its merge lands')
    from agent_runner import join as J, state as S
    state.init(repo)
    clone = tmp / 'clone'
    git(tmp, 'clone', '-q', str(repo), str(clone))
    d = S.SLOTS_DIR / 'merge3'
    if d.exists():
        git(repo, 'worktree', 'remove', '--force', str(d))
    git(clone, 'worktree', 'add', '-q', '--detach', str(d), 'origin/main')
    check(J.common_dir(d) != J.common_dir(repo), 'the folder belongs to the clone first')
    restore = patched(log=lambda *a, **k: None)
    try:
        d = slots.worktree('merge3', 'main')
        eq(J.common_dir(d), J.common_dir(repo), 'now it belongs to this repo')
        check(str(d) not in git(clone, 'worktree', 'list'), 'dropped from the clone\'s worktree list')
        eq(J.merge_into(d, 'task/B1', 'merge B1', 'B1'), [], 'task/B1 merges there')
        check('b1.py' in git(d, 'ls-tree', '--name-only', 'HEAD').split(), 'its merge commit holds b1.py')
    finally:
        restore()


def test_gated_moves(tmp: Path):
    print('F493: main moved only by gated merges on other files is not tested again; else it is')
    repo = tmp / 'f493'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    base = git(repo, 'rev-parse', 'HEAD').strip()
    git(repo, 'checkout', '-q', '-b', 'mine')
    (repo / 'mine.py').write_text('# mine\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'mine')
    merged = git(repo, 'rev-parse', 'HEAD').strip()

    def land(tid: str, f: str, gated: bool = True) -> str:
        git(repo, 'checkout', '-q', 'main')
        if gated:
            git(repo, 'checkout', '-q', '-b', f'task/{tid}')
        (repo / f).write_text(f'# {tid}\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', tid)
        if gated:
            git(repo, 'checkout', '-q', 'main')
            git(repo, 'merge', '-q', '--no-ff', '-m', f"Merge branch 'task/{tid}'", f'task/{tid}')
        return git(repo, 'rev-parse', 'HEAD').strip()

    def skips(new: str) -> bool:
        moved = git(repo, 'diff', '--name-only', base, new).split()
        return GM.moved_by_gated_only(base, new, merged, moved)

    old = GM.git
    GM.git = lambda *a, cwd=None, **k: old(*a, cwd=cwd or repo, **k)
    try:
        eq(skips(land('D1', 'doc.md')), True, 'a gated merge on another file: not tested again')
        eq(skips(land('D2', 'mine.py')), False, 'a gated merge sharing a file: tested again')
        git(repo, 'reset', '-q', '--hard', 'HEAD~1')
        eq(skips(land('H1', 'hand.py', gated=False)), False, 'a hand commit: tested again')
        git(repo, 'reset', '-q', '--hard', 'HEAD~1')
        eq(skips(land('G1', 'runner.toml')), False, 'a gated merge changing runner.toml: tested again')
    finally:
        GM.git = old


def test_file_misses(tmp: Path):
    print('F637: landing counts files the branch touched but its files: did not name, and listed ones never touched')
    from agent_runner import file_miss as FM, land as L
    repo = tmp / 'misses'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **B3** three | files: b3.py, lib/**, gone.py\n',
                                       encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    base = git(repo, 'rev-parse', 'main')
    git(repo, 'checkout', '-q', '-b', 'task/B3')
    (repo / 'lib').mkdir()
    for f in ('b3.py', 'lib/x.py', 'extra.py', 'CHANGELOG.md'):
        (repo / f).write_text('# B3\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'B3: three')
    git(repo, 'checkout', '-q', 'main')
    git(repo, 'merge', '-q', '--no-ff', '-m', 'B3 merged', 'task/B3')
    state.init(repo)
    restore = patched(log=lambda *a, **k: None)
    try:
        L.record_landed('B3', 'main', base, git(repo, 'rev-parse', 'main'), M)
    finally:
        restore()
    rows = FM.load()
    eq([(r['id'], r['unlisted'], r['unused']) for r in rows], [('B3', ['extra.py'], ['gone.py'])],
       'the unlisted extra.py and the untouched gone.py are counted; lib/** and CHANGELOG.md are not misses')
    text = FM.rate_text()
    check('1 of 1' in text and 'extra.py (1)' in text, 'the rate line names the miss', text)


def test_red_main(tmp: Path):
    print('B1003: main red on a lint error: a merge is held, not parked; one critical fix is filed; it lands after')
    import threading
    import time
    from agent_runner import red_main as RM
    repo = tmp / 'red'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **B1** one | files: b1.py\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'lint.sh').write_text('if [ -f bad.rs ]; then echo "error: function \'unused\' is never used"; '
                                  'echo "error: could not compile"; exit 1; fi\n', encoding='utf-8')
    (repo / 'bad.rs').write_text('fn unused() {}\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "sh lint.sh"\nmin_free_gb = 0\nremote = false\n'
                                      'repair_merges = false\nfix_merges = false\nbatch_max = 1\n'
                                      'merge_queue = false\n', encoding='utf-8')  # F767d: the old path's hold
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start, with main red')
    git(repo, 'checkout', '-q', '-b', 'task/B1')
    (repo / 'b1.py').write_text('# B1\n', encoding='utf-8')
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [x] **B1** one | files: b1.py\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'B1: b1')
    git(repo, 'checkout', '-q', 'main')
    state.init(repo)
    restore = patched(note=lambda *a, **k: None, published=lambda *a, **k: None)
    poll, RM.POLL = RM.POLL, 0.1
    out = []
    try:
        th = threading.Thread(target=lambda: out.append(M.merge('B1', 'main')), daemon=True)
        th.start()
        until = time.time() + 60
        while 'B1' not in RM.HELD and th.is_alive() and time.time() < until:
            time.sleep(0.1)
        todo = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
        fixes = [l for l in todo.splitlines() if RM.MARK in l]
        check(th.is_alive() and out == [], 'B1 is held while main is red, not parked', out)
        eq(len(fixes), 1, 'one critical task is filed to fix main')
        check(fixes and 'critical' in fixes[0], 'and it is critical', fixes)
        fix = RM.open_fix()
        git(repo, 'rm', '-q', 'bad.rs')  # the fix lands: main is green, its task ticked
        (repo / 'plan/TODO.md').write_text(todo.replace(f'- [ ] **{fix}**', f'- [x] **{fix}**'), encoding='utf-8')
        git(repo, 'commit', '-qam', f'{fix}: main passes its gate again')
        th.join(60)
        eq((th.is_alive(), out), (False, [None]), 'once the fix landed, B1 merges by itself')
        check((repo / 'b1.py').exists() and 'BLOCKED' not in (repo / 'plan/TODO.md').read_text(encoding='utf-8'),
              'B1 landed, and nobody had to edit a line', (repo / 'plan/TODO.md').read_text(encoding='utf-8'))
        check(not git(repo, 'branch', '--list', 'wip/B1'), 'B1 was never parked on wip/B1')
    finally:
        RM.POLL = poll
        restore()


def test_edits_held(tmp: Path):
    print('B1034: a merge held by the main checkout\'s edits past 30 min raises one Needs you ask')
    import json
    import time
    from agent_runner import asks, edits_held as EH, loop
    from agent_runner import state as S
    repo = tmp / 'dirty'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'x.py').write_text('x\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    (repo / 'x.py').write_text('edited by a person\n', encoding='utf-8')  # the dirty main checkout
    state.init(repo)
    alarms = []
    alarm, S.alarm = S.alarm, lambda *a: alarms.append(a)
    try:
        why, t0 = 'uncommitted edits in the main checkout to x.py', time.time()
        c = S.C  # B1186: the test project's notes, never the real checkout's (concurrent gates raced on its asks/)
        f = asks.ask_file('B1', c)
        check(str(f).startswith(str(repo)), 'the ask file is in the test project', f)
        check(not EH.held('B1', why, t0, now=t0 + 29 * 60, c=c) and not f.exists(), 'no ask before 30 min')
        check(EH.held('B1', why, t0, now=t0 + 31 * 60, c=c), 'past 30 min it asks')
        check(not EH.held('B1', why, t0, now=t0 + 61 * 60, c=c), 'and only once')
        d = json.loads(f.read_text(encoding='utf-8'))
        check('Commit' in d['summary'] and d['steps'], 'the ask file says what to do', d)
        eq(len(alarms), 1, 'one alarm says it needs a person')
        check('edits_held.held(' in Path(loop.__file__).read_text(encoding='utf-8'), 'the merge wait calls it')
        EH.forget('B1', c)
        check(not f.exists(), 'once the edits are gone the ask goes')
    finally:
        S.alarm = alarm


def test_dirty_land(tmp: Path):
    print('F800: plan edits in the main checkout are committed before the land; code edits it touches stop it once')
    from agent_runner import edits_held as EH, freeze
    from agent_runner import state as S
    (tmp / 'f800a').mkdir()
    (tmp / 'f800b').mkdir()
    repo = make_repo(tmp / 'f800a')
    state.init(repo)
    (repo / 'plan/TODO.md').write_text('# TODO\n\nleft by the runner\n', encoding='utf-8')
    merged = git(repo, 'rev-parse', 'task/B1').strip()
    eq(land.land('B1', 'main', merged), None, 'the merge lands over a dirty plan/TODO.md')
    eq(git(repo, 'status', '--porcelain').strip(), '', 'the plan edit is committed')
    check('left by the runner' in git(repo, 'show', 'HEAD^1:plan/TODO.md')
          or 'left by the runner' in git(repo, 'show', 'HEAD:plan/TODO.md').strip(), 'with its text')
    repo2 = make_repo(tmp / 'f800b')
    state.init(repo2)
    (repo2 / 'b2.py').write_text('a person edits it\n', encoding='utf-8')
    merged = git(repo2, 'rev-parse', 'task/B2').strip()
    alarms = []
    saved = (S.alarm, land.LAND_WAIT, freeze.pause, land.alarm)
    S.alarm = land.alarm = lambda *a: alarms.append(a)
    land.LAND_WAIT, freeze.pause = 0.5, lambda s: time.sleep(0.2)
    EH.stall_over()
    try:
        why = land.land('B2', 'main', merged)
        check(why and why.startswith(join.EDITED), 'a code edit the merge changes stops it', why)
        why = land.land('B2', 'main', merged)
        check(why and why.startswith(join.EDITED), 'again, for the next try', why)
        eq(len(alarms), 1, 'one notify for the stall, not one per try')
        eq((repo2 / 'b2.py').read_text(encoding='utf-8'), 'a person edits it\n', 'the edit is untouched')
        eq(git(repo2, 'log', '-1', '--format=%s').strip(), 'start', 'nothing landed, no repair commit')
    finally:
        S.alarm, land.LAND_WAIT, freeze.pause, land.alarm = saved
        EH.stall_over()


def test_research_queues(tmp: Path):
    print('F744: research whose diff changes code: approve off lands the findings and queues the rest; on, it asks')
    repo = tmp / 'research'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    (repo / 'plan').mkdir()
    (repo / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n- [ ] **R1** research one | files: plan/r1.md\n'
                                       '- [ ] **R2** research two | files: plan/r2.md\n'
                                       '- [ ] **R3** research three | files: plan/r3.md\n', encoding='utf-8')
    (repo / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    (repo / 'a.py').write_text('# a\n', encoding='utf-8')
    (repo / 'runner.toml').write_text('[run]\ntest = "true"\nmin_free_gb = 0\nremote = false\n', encoding='utf-8')
    (repo / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    for tid in ('R1', 'R2'):
        git(repo, 'checkout', '-q', '-b', f'task/{tid}')
        (repo / f'plan/{tid.lower()}.md').write_text('findings\n', encoding='utf-8')
        (repo / 'a.py').write_text(f'# a by {tid}\n', encoding='utf-8')
        (repo / f'{tid.lower()}.py').write_text('x = 1\n', encoding='utf-8')
        (repo / 'docs').mkdir(exist_ok=True)
        (repo / f'docs/{tid.lower()}.md').write_text('a doc note\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', f'{tid}: findings and code')
        git(repo, 'checkout', '-q', 'main')
    m_state.init(repo)
    said = []
    from agent_runner import research_queue as RQ
    asks = RQ.asks
    eq(asks(), False, 'approve is off here')
    restore = patched(log=lambda msg, *a, **k: said.append(msg))
    try:
        eq(sorted(M.research_code('R1', 'main')), ['a.py', 'r1.py'], 'R1 changes code')
        eq(M.research_held('R1', 'main'), None, 'approve off: R1 is not held')
        eq(sorted(git(repo, 'diff', '--name-only', 'main...task/R1').split()), ['docs/r1.md', 'plan/r1.md'], 'task/R1 keeps its findings and Markdown (F755)')
        eq(sorted(git(repo, 'diff', '--name-only', 'main...wip/R1').split()), ['a.py', 'docs/r1.md', 'plan/r1.md', 'r1.py'],
           'the whole work is kept on wip/R1')
        todo = (repo / 'plan/TODO.md').read_text(encoding='utf-8')
        line = next((l for l in todo.splitlines() if 'wip/R1' in l), '')
        check('files: a.py,r1.py' in line and '[ ] **R1**' in todo, 'a follow-up names the other files; R1 stays open', todo)
        check(any('landing only its findings, the rest queued as' in m for m in said), 'one run-log line says so', said)
        eq(git(repo, 'status', '--porcelain'), '', 'the plan change is committed')
        RQ.asks = lambda: True
        try:
            why = M.research_held('R2', 'main') or ''
        finally:
            RQ.asks = asks
        check('blocked on a person' in why, 'approve on: R2 is held', why)
        check('Ship these changes?' in (repo / 'plan/TODO.md').read_text(encoding='utf-8'), 'with the card', why)
        eq(git(repo, 'diff', '--name-only', 'main...task/R2').split(), ['a.py', 'docs/r2.md', 'plan/r2.md', 'r2.py'], 'task/R2 untouched')
        print('F755: a research diff that changes only Markdown beyond its findings is not held')
        git(repo, 'checkout', '-q', '-b', 'task/R3', 'main')
        (repo / 'docs').mkdir(exist_ok=True)
        (repo / 'docs/r3.md').write_text('note\n', encoding='utf-8')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'R3: a doc note')
        git(repo, 'checkout', '-q', 'main')
        eq(M.research_code('R3', 'main'), [], 'Markdown only is no code')
    finally:
        restore()


def test_gate_hang(repo: Path):
    print('B1097: the merge gate stops on hanging (no output, no CPU), not on being slow and busy')
    from agent_runner import quiet, state
    m_state.init(repo)
    run, poll = state.C.run, quiet.POLL
    saved = {k: run[k] for k in ('test', 'idle_timeout', 'gate_timeout', 'test_since')}
    said = []
    restore = patched(log=lambda msg, *a, **k: said.append(msg))
    quiet.POLL = 0.2
    try:
        run.update(idle_timeout=1, gate_timeout=30, test_since='')
        py = shlex.quote(sys.executable)
        run['test'] = f"{py} -c 'import time\nt=time.time()\nwhile time.time()-t<3: pass'"
        rc, out = M.merge_gate('B1', repo, dict(os.environ))
        eq(rc, 0, 'a busy gate (CPU only, past the idle limit) passes')
        run['test'] = f"{py} -c 'import time; time.sleep(60)'"
        t0 = time.time()
        rc, out = M.merge_gate('B1', repo, dict(os.environ))
        eq(rc, 124, 'a silent hung gate is stopped and counts as failing')
        check(time.time() - t0 < 15 and 'no output and no CPU' in out, 'by the idle rule, soon', out)
        check(any('the gate was stopped: no output and no CPU' in m for m in said), 'the run log says which rule', said)
        run['gate_timeout'] = 2
        run['test'] = f"{py} -c 'import time\nwhile True: print(1, flush=True); time.sleep(0.1)'"
        rc, out = M.merge_gate('B1', repo, dict(os.environ))
        check(rc == 124 and 'total limit of 2s' in out, 'the total limit is the backstop', out)
    finally:
        quiet.POLL = poll
        run.update(saved)
        restore()


class FakeQueue:
    """What merge_run._queue_repair calls on its QueueRun: its outcome only."""
    def __init__(self, tid: str, out: str):
        self.out, self.why, self.got = {tid: out}, {tid: 'its gate failed: ' + out}, []
        self.limits = lambda: False  # B1185: _queue_repair waits on q.limits; no usage limit here

    def requeue(self, tid):
        self.got.append(('requeue', tid))

    def _remote(self):
        return ''  # B1180: no upstream to take in

    def give_up(self, tid, why):
        self.got.append(('give_up', why))


def test_fixable_fails(tmp: Path):
    print('B1126: a red shared branch waits for its fix, a first conflict starts again fresh; nobody is asked')
    from agent_runner import merge_fixable as MF, merge_run, red_queue
    (tmp / 'b1126').mkdir()
    repo = make_repo(tmp / 'b1126')
    state.init(repo)
    repairs = []
    saved = (M.repair_merge, M.agent_held, red_queue.check, red_queue.wait_fix, M.fix_ahead)
    M.repair_merge = lambda *a, **k: repairs.append(a[0]) or 'the repair session committed nothing'
    M.agent_held = lambda: ''
    red_queue.check = lambda tid, branch, d, out, **_: 'B9'
    red_queue.wait_fix = lambda tid, fix, branch: None
    restore = patched(log=lambda *a, **k: None)
    try:
        q = FakeQueue('B1', 'FAILED tests/test_x.py')
        merge_run._queue_repair(q, 'B1', 'main')
        eq(q.got, [('requeue', 'B1')], 'a gate failing as main fails alone: queued again once the fix landed')
        eq(repairs, [], 'and no repair session was spent on it')

        git(repo, 'checkout', '-q', '-b', 'task/B3')
        (repo / 'a.py').write_text('# theirs\n', encoding='utf-8')
        git(repo, 'commit', '-qam', 'B3: a')
        git(repo, 'checkout', '-q', 'main')
        (repo / 'a.py').write_text('# ours\n', encoding='utf-8')
        git(repo, 'commit', '-qam', 'main moves a')
        q = FakeQueue('B3', 'x')
        merge_run._queue_repair(q, 'B3', 'main')
        why = q.got[0][1] if q.got and q.got[0][0] == 'give_up' else ''
        check(why.startswith(MF.FRESH), 'a conflict the repair cannot merge: its why says it starts again fresh', q.got)
        git(repo, 'branch', 'wip/B3', 'task/B3')
        check(MF.fresh_park('B3', 'wip/B3', why), 'that park is forgiven')
        check('B3' not in sched.parked_attempts(), 'and does not count toward asking a person')
        check(not MF.conflict_redo('B3', 'conflict').startswith(MF.FRESH), 'a second conflict asks as before')

        M.fix_ahead = lambda tid, branch: 'the fix session committed nothing'
        check(merge_run.tries('B2', 'main').startswith(MF.FRESH), 'a conflict fix ahead that fails: starts again fresh')
    finally:
        (M.repair_merge, M.agent_held, red_queue.check, red_queue.wait_fix, M.fix_ahead) = saved
        restore()


def test_flake_marker_line(tmp: Path):
    """B1181/F819: a repair answer that only mentions the FLAKE:/MAIN: markers files no flaky tests."""
    from agent_runner import red_queue
    log = tmp / 'fixer-b1181.log'
    for bullet in ('- **FLAKE: / MAIN:**: I am giving neither, because no test failed and main is not broken.',
                   "- **`FLAKE:` / `MAIN:`:** I'm giving neither, because no test failed and main isn't broken."):
        log.write_text(f'\n=== now\nchecked it\n{bullet}\n', encoding='utf-8')
        eq(M.flake_said(log), [], f'prose is no FLAKE line: {bullet}')
        eq(red_queue.mains_own_said(f'checked it\n{bullet}\n', 'main'), None, f'nor a MAIN line: {bullet}')
    log.write_text('\n=== now\n- **FLAKE:** `LogPanelTest`, TimerTest\n', encoding='utf-8')
    eq(M.flake_said(log), ['LogPanelTest', 'TimerTest'], 'a bold marker line still counts')
    eq(red_queue.mains_own_said('MAIN: check.py\n', 'main'), ['check.py'], 'a real MAIN line still counts')
    eq(M.flake_names('LogPanelTest, because no test failed and main is not broken.'), ['LogPanelTest'],
       'a sentence is never a test name')


def test_killed_gate_reruns(tmp: Path):
    print('B1304b: a gate with a process killed by signal 9 runs again once memory is back: no repair, no strike')
    from agent_runner import merge_run, merge_retry, red_queue
    (tmp / 'b1304b').mkdir()
    repo = make_repo(tmp / 'b1304b')
    state.init(repo)
    repairs = []
    saved = (M.repair_merge, M.agent_held, red_queue.check, merge_retry.wait_memory.__defaults__)
    M.repair_merge = lambda *a, **k: repairs.append(a[0]) or 'the repair session committed nothing'
    M.agent_held = lambda: ''
    red_queue.check = lambda tid, branch, d, out, **_: None
    merge_retry.wait_memory.__defaults__ = (lambda: True, 1, 0)
    restore = patched(log=lambda *a, **k: None)
    try:
        q = FakeQueue('B1', 'error: compile command failed due to signal 9 (use -v to see invocation)')
        merge_run._queue_repair(q, 'B1', 'main')
        eq(repairs, [], 'no repair session is spent on a killed gate')
        eq(q.got, [('requeue', 'B1')], 'the gate runs again, and the task is not parked')
        check(merge_retry.killed('the system is running low on memory'), 'the memory guard counts too')
        check(not merge_retry.killed('FAILED tests/test_x.py'), 'a plain failure does not')
        # T273: a real gate loop whose test process gets SIGKILL (what the OOM killer sends), its real output
        real = subprocess.run(['bash', '-c', 'for t in x; do echo "== $t"; timeout 900 python3 -c '
                               '"import os; os.kill(os.getpid(), 9)" || { echo "FAILED or timed out: $t"; exit 1; }; done'],
                              capture_output=True, text=True)
        check(merge_retry.killed(real.stdout + real.stderr), f'a really killed gate counts: {real.stderr!r}')
    finally:
        (M.repair_merge, M.agent_held, red_queue.check, merge_retry.wait_memory.__defaults__) = saved
        restore()


def test_killed_batch_stays(tmp: Path):
    print('B1358: a batch gate killed by signal 9 runs the same batch again: no blame, no task evicted')
    from agent_runner import merge_retry
    (tmp / 'b1358').mkdir()
    repo = make_repo(tmp / 'b1358')
    state.init(repo)
    runs, blamed = [], []
    saved = (M.tested, M.blame, M.merge_fixable.red_out, merge_retry.wait_memory.__defaults__)

    def fake_tested(tid, d, base, tids=None):
        runs.append(list(tids))
        if len(runs) == 1:
            M.C.notes('merge-gate.log').write_text('== tests/test_x.py\nKilled\nerror: compile failed due to signal 9\n')
            M.FAILED[tid] = ['test_x']
            return 'the tests fail after the merge: signal 9'
        return None
    M.tested = fake_tested
    M.blame = lambda tids, *a: blamed.append(tids) or [tids[-1]]
    M.merge_fixable.red_out = lambda *a: blamed.append(a) or ['R1']
    merge_retry.wait_memory.__defaults__ = (lambda: True, 1, 0)
    restore = patched(log=lambda *a, **k: None)
    try:
        t = turn(repo, 'B1', solo=False)
        t.riders, t.merged, t.base = ['R1', 'R2'], 'HEAD', 'HEAD'
        got = M.batch_test(t)
        eq(got, None, 'the batch passes on its rerun')
        eq(runs, [['B1', 'R1', 'R2']] * 2, 'the same batch ran the gate again')
        eq(blamed, [], 'no task of the batch is blamed or sent out')
        eq(M.ALONE & {'B1', 'R1', 'R2'}, set(), 'none merges alone')
    finally:
        M.tested, M.blame, M.merge_fixable.red_out, merge_retry.wait_memory.__defaults__ = saved
        M.FAILED.pop('B1', None)
        restore()


def test_stale_recheck(tmp: Path):
    print('B1332: a task that waited while main moved by more than N commits is checked again before it joins a merge')
    from agent_runner import merge_recheck as MR, merge_run
    (tmp / 'b1332').mkdir()
    repo = make_repo(tmp / 'b1332')
    toml = repo / 'runner.toml'
    toml.write_text(toml.read_text(encoding='utf-8') + 'test_since = "python3 check.py"\n', encoding='utf-8')
    (repo / 'check.py').write_text('import os, sys\nsys.exit(1 if os.path.exists("b1.py") else 0)\n', encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'main gains a check that B1 breaks')
    for i in range(MR.BEHIND):
        git(repo, 'commit', '-q', '--allow-empty', '-m', f'main moves {i}')
    state.init(repo)
    tried = []
    saved = (M.merge_tries, merge_run.on)
    M.merge_tries = lambda tid, branch: tried.append(tid)
    merge_run.on = lambda: False
    restore = patched(log=lambda *a, **k: None, ROOT=repo)
    try:
        why = M.merge('B1', 'main')
        eq(tried, [], 'a task failing on the new main never joins a merge')
        check(bool(why) and MR.SAID in why, 'its why goes back to its session', why)
        eq(M.merge('B2', 'main'), None, 'a task that passes on the new main goes on to the merge')
        eq(tried, ['B2'], 'and joins it')
    finally:
        (M.merge_tries, merge_run.on) = saved
        restore()


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['CLAUDE_CONFIG_DIR'] = tmp
        repo = make_repo(Path(tmp))
        return report([lambda: test_build(repo), lambda: test_test(repo), lambda: test_land(repo),
                       lambda: test_release_holds(repo), lambda: test_foreign_folder(repo, Path(tmp)),
                       lambda: test_gated_moves(Path(tmp)), lambda: test_file_misses(Path(tmp)),
                       lambda: test_red_main(Path(tmp)), lambda: test_edits_held(Path(tmp)), lambda: test_dirty_land(Path(tmp)),
                       lambda: test_research_queues(Path(tmp)), lambda: test_gate_hang(repo),
                       lambda: test_fixable_fails(Path(tmp)), lambda: test_flake_marker_line(Path(tmp)),
                       lambda: test_killed_gate_reruns(Path(tmp)), lambda: test_killed_batch_stays(Path(tmp)),
                       lambda: test_stale_recheck(Path(tmp))])


if __name__ == '__main__':
    sys.exit(main())
