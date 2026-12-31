#!/usr/bin/env python3
"""B879: cut-off gates don't count toward done's failed-gate cap, and a capped --blocked done whose gate passes ends done."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

from _check import eq, check, report


def test_cut_offs_then_pass_ends_done():
    print('B879: 2 cut-off + 2 failed gates, then a pass on a --blocked done, ends done')
    from agent_runner.done import MAX_FAILS, cut_off, fails, fails_file, last_fail, unblock_on_pass
    with tempfile.TemporaryDirectory() as t:
        cwd = Path(t)
        subprocess.run(['git', 'init', '-q'], cwd=cwd, check=True)
        for rc in (124, -9, 1, 1):
            if not cut_off(rc):
                fails(cwd, 'X1', add=True, content='h')
        eq(last_fail(fails_file(cwd, 'X1'))[0], 2, 'only the two real failures count')
        check(not cut_off(1) and cut_off(None) and cut_off(137), 'cut-off exits told apart')
        fails(cwd, 'X1', add=True, content='h')
        capped = last_fail(fails_file(cwd, 'X1'))[0] >= MAX_FAILS
        check(capped, 'three real failures reach the cap')
        a = SimpleNamespace(blocked='gate failed 3 times', after=None, until=None)
        check(unblock_on_pass(a, capped, 'test', False), 'a passing gate drops the block')
        eq(a.blocked, None, 'marked done, not blocked')
        d = SimpleNamespace(blocked='DECIDE: which? [A / B]', after=None, until=None)
        check(not unblock_on_pass(d, capped, 'test', False), 'a DECIDE block stays')
        u = SimpleNamespace(blocked='waits', after=None, until=None)
        check(not unblock_on_pass(u, False, 'test', False), 'an uncapped block stays')


def test_affected_tests_f549():
    print('F549: done runs [run] affected_tests on the changed files; the merge runs the whole gate')
    import os
    from unittest import mock
    from agent_runner.done import affected_cmd
    eq(affected_cmd('pt {files} -q', ['a.py', 'b c.py']), "pt a.py 'b c.py' -q", '{files} is replaced, quoted')
    eq(affected_cmd('pt', ['a.py']), 'pt a.py', 'else they are appended')
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME': str(tmp / 'home')}):
            affected_run(tmp)


def affected_run(tmp: Path):
    import test_runner as TR
    from _check import git, has, run
    R = TR.m_state
    repo = TR.make_repo(tmp)
    ran = tmp / 'ran'
    (repo / 'affected.py').write_text(
        f'import os, sys; open({str(ran)!r}, "a").write(" ".join(sys.argv[1:]) + "|" '
        f'+ os.environ.get("AGENT_RUNNER_CHANGED", "").replace("\\n", ",") + "\\n")\n', encoding='utf-8')
    toml = (repo / 'runner.toml').read_text(encoding='utf-8')
    (repo / 'runner.toml').write_text(toml.replace('test = "python3 check.py"\n',
                                                   'test = "python3 check.py"\naffected_tests = "python3 affected.py"\n'),
                                      encoding='utf-8')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'affected_tests')
    git(repo, 'push', '-q', 'origin', 'main')
    R.init(repo)
    todo = repo / 'plan/TODO.md'
    todo.write_text(todo.read_text().replace('### Stretch', '- [ ] **G2** code | files: g2.py\n\n### Stretch'))
    git(repo, 'commit', '-qam', 'plan: G2')
    d = TR.task_branch(repo, 1, 'G2')
    (d / 'g2.py').write_text('# g2\n', encoding='utf-8')
    (d / 'BROKEN').write_text('', encoding='utf-8')  # the whole gate fails while it is there
    r = run(d, 'done', 'G2', 'G2: code')
    check(r.returncode == 0, 'done runs the affected tests, not the whole gate', r.stdout + r.stderr)
    has(r.stdout, r'affected tests passed', 'saying what ran')
    got = ran.read_text() if ran.exists() else ''
    check('g2.py' in got.split('|')[0] and 'BROKEN' in got, 'given the changed files', got)
    check('g2.py' in got.split('|')[-1], 'in $AGENT_RUNNER_CHANGED too', got)
    check(not TR.m_merge.gated('G2'), 'the whole gate did not pass on it')
    git(d, 'checkout', '-q', '--detach')
    R.C.run['repair_merges'] = False
    has(TR.m_merge.merge('G2', 'main') or '', r'tests fail after the merge', 'so the merge runs the whole gate, which fails')
    R.C.run['repair_merges'] = True


def test_changelog_f683():
    print('F683: done --changelog writes the line under Unreleased')
    from agent_runner.done import changelog_line
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / 'CHANGELOG.md'
        f.write_text('# Changelog\n\n## Unreleased\n\n- Fixed: old (B1)\n\n## 1.0.0\n\n- Added: x (F1)\n', encoding='utf-8')
        check(changelog_line(Path(t) / 'none', 'Added: a thing', 'F9') is None, 'no CHANGELOG.md: none made')
        check(changelog_line(Path(t), 'Added: a thing', 'F9'), 'written')
        eq(f.read_text(encoding='utf-8'), '# Changelog\n\n## Unreleased\n\n- Added: a thing (F9)\n- Fixed: old (B1)\n'
           '\n## 1.0.0\n\n- Added: x (F1)\n', 'first under Unreleased')
        check(not changelog_line(Path(t), 'Added: a thing (F9)', 'F9'), 'not twice')
        f.write_text('# Changelog\n\n## 1.0.0\n\n- Added: x (F1)\n', encoding='utf-8')
        changelog_line(Path(t), 'Fixed: y', 'B2')
        eq(f.read_text(encoding='utf-8'), '# Changelog\n\n## Unreleased\n\n- Fixed: y (B2)\n\n## 1.0.0\n\n- Added: x (F1)\n',
           'Unreleased made above the newest release')


def test_drop_leftovers_b1139():
    print('B1139: a landed task drops its leftover/<ID> branches, not others')
    from agent_runner.done import drop_leftovers
    with tempfile.TemporaryDirectory() as t:
        cwd = Path(t)
        g = lambda *a: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True)
        g('init', '-q')
        g('-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-q', '--allow-empty', '-m', 'x')
        for b in ('leftover/B1', 'leftover/B1-2', 'leftover/B12', 'leftover/B2'):
            g('branch', b)
        out = drop_leftovers('B1', cwd)
        left = subprocess.run(['git', 'branch', '--format=%(refname:short)'], cwd=cwd, capture_output=True,
                              text=True).stdout.split()
        eq(sorted(b for b in left if b.startswith('leftover/')), ['leftover/B12', 'leftover/B2'], 'only B1 dropped')
        eq(len(out), 2, 'both said')


def test_drop_leftovers_remote_t170():
    print('T170: a landed task drops its leftover/<ID> branches from origin too, not others')
    from agent_runner.done import drop_leftovers
    with tempfile.TemporaryDirectory() as t:
        cwd, bare = Path(t) / 'w', Path(t) / 'o.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(bare)], check=True, capture_output=True)
        cwd.mkdir()
        g = lambda *a: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True)
        g('init', '-q')
        g('-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-q', '--allow-empty', '-m', 'x')
        g('remote', 'add', 'origin', str(bare))
        bs = ('leftover/B1', 'leftover/B1-2', 'leftover/B12', 'leftover/B2')
        for b in bs:
            g('branch', b)
        g('push', '-q', 'origin', *bs)
        out = drop_leftovers('B1', cwd)
        heads = subprocess.run(['git', 'for-each-ref', '--format=%(refname:short)', 'refs/heads'], cwd=bare,
                               capture_output=True, text=True).stdout.split()
        eq(sorted(heads), ['leftover/B12', 'leftover/B2'], 'only B1 dropped on origin')
        check(any('deleted leftover/B1 from origin' in o for o in out), f'remote delete said: {out}')
        eq(len(out), 4, 'local and remote, both said')


def test_finish_waits_for_done_b1309():
    print('B1309: finish run while a done of the slot is still running is refused, not accepted')
    import os
    import sys
    from unittest import mock
    from agent_runner import tools
    with tempfile.TemporaryDirectory() as t:
        mark = Path(t) / 'slot9.doing'
        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
        try:
            mark.write_text(str(p.pid))
            end = Path(t) / 'slot9.end'
            with mock.patch.dict(os.environ, {'AGENT_RUNNER_SLOT': '9', 'AGENT_RUNNER_FINISH_WAIT': '0.5'}), \
                    mock.patch.object(tools, 'done_running_mark', lambda *a, **k: mark, create=True), \
                    mock.patch.object(tools, 'end_mark', lambda *a, **k: end), \
                    mock.patch('agent_runner.config.finished_mark', lambda *a, **k: Path(t) / 'slot9.finished'), \
                    mock.patch.object(tools, 'task_here', lambda *a, **k: ''), \
                    mock.patch('agent_runner.gitops.git', lambda *a, **k: SimpleNamespace(stdout='')):
                rc = tools.cmd_finish(['summary'])
            eq(rc, 1, 'finish refused while done runs')
            check(not end.exists(), 'no end mark left: the session goes on')
        finally:
            p.kill()
            p.wait()
        check(not tools.done_running_pid(mark), 'a dead done no longer holds finish')


def test_taken_elsewhere_b1339():
    print('B1339: done run outside the worktree that holds task/<ID> (a take) refuses, and commits nothing there')
    import os
    from unittest import mock
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        with mock.patch.dict(os.environ, {'AGENT_RUNNER_HOME': str(tmp / 'home')}):
            taken_run(tmp)


def taken_run(tmp: Path):
    import test_runner as TR
    from _check import git, has, run
    repo = TR.make_repo(tmp)
    todo = repo / 'plan/TODO.md'
    todo.write_text(todo.read_text().replace('### Stretch', '- [ ] **R9** research | files: docs/research/r9.md\n\n### Stretch'))
    git(repo, 'commit', '-qam', 'plan: R9')
    d = tmp / 'take-R9'
    git(repo, 'worktree', 'add', '-q', '-b', 'task/R9', str(d), 'main')
    (d / 'docs/research').mkdir(parents=True)
    (d / 'docs/research/r9.md').write_text('# findings\n', encoding='utf-8')
    head = git(repo, 'rev-parse', 'HEAD').strip()
    r = run(repo, 'done', 'R9', 'R9 findings')
    check(r.returncode != 0, 'done in the main checkout refuses', r.stdout + r.stderr)
    has(r.stderr, r'take-R9', 'naming the worktree that holds task/R9')
    eq(git(repo, 'rev-parse', 'HEAD').strip(), head, 'nothing committed on main')
    r = run(d, 'done', 'R9', 'R9 findings')
    check(r.returncode == 0, 'done in the take worktree passes', r.stdout + r.stderr)
    names = git(d, 'show', '--name-only', '--format=', 'HEAD').split()
    check('docs/research/r9.md' in names, 'its commit holds the new findings file', names)


if __name__ == '__main__':
    raise SystemExit(report([test_cut_offs_then_pass_ends_done, test_affected_tests_f549, test_changelog_f683, test_drop_leftovers_b1139,
                           test_drop_leftovers_remote_t170, test_finish_waits_for_done_b1309,
                           test_taken_elsewhere_b1339]))
