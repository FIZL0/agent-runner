#!/usr/bin/env python3
"""F856: `done` tries the work on the latest main before the merge queue, and sends a failure back to the session.

    python3 tests/test_done_premerge.py        (no network; a few seconds, mostly git)

The project's quick check (`[run] test_since`) here is a line cap: no .py file over 12 lines. The task's own
diff keeps a.py under it; main gains lines in a.py meanwhile, and only the merge crosses the cap.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, git, has, report, run  # noqa: E402
from agent_runner import done_premerge  # noqa: E402

CAP = ('import pathlib, sys\n'
       'big = [p for p in pathlib.Path(".").glob("*.py") if len(p.read_text().splitlines()) > 12]\n'
       'print("over the line cap:", big) if big else None\n'
       'sys.exit(1 if big else 0)\n')


def make(tmp: Path) -> tuple[Path, dict]:
    root = tmp / 'proj'
    root.mkdir()
    git(root, 'init', '-q', '-b', 'main')
    (root / 'cap.py').write_text(CAP, encoding='utf-8')
    (root / 'a.py').write_text(''.join(f'x{i} = {i}\n' for i in range(6)), encoding='utf-8')
    (root / 'runner.toml').write_text('[run]\nmode = "careful"\nremote = false\nreview = false\n'
                                      'test = "python3 cap.py"\ntest_since = "python3 cap.py {base}"\n',
                                      encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'start')
    env = {**os.environ, 'AGENT_RUNNER_REPO': str(root)}
    for k in ('AGENT_RUNNER', 'AGENT_RUNNER_NO_PREMERGE', 'AGENT_RUNNER_SLOT'):
        env.pop(k, None)
    for text in ('grow a | files: a.py', 'small a | files: a.py'):
        check(run(root, 'plan', 'add', 'B', text, env=env).returncode == 0, f'added {text}')
    git(root, 'add', '-A')
    if git(root, 'status', '--porcelain'):
        git(root, 'commit', '-qm', 'plan')
    return root, env


def test_main_pushes_over_cap():
    print('F856: main gains lines that push the task\'s file over the cap: done sends it back, not to the queue')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        git(root, 'checkout', '-q', '-b', 'task/B1')
        a = root / 'a.py'
        a.write_text(a.read_text() + ''.join(f'y{i} = {i}\n' for i in range(4)), encoding='utf-8')  # 10 lines
        git(root, 'commit', '-qam', 'B1: grow a at the end')
        git(root, 'checkout', '-q', 'main')
        a.write_text(''.join(f'z{i} = {i}\n' for i in range(4)) + a.read_text(), encoding='utf-8')  # 10 on main
        git(root, 'commit', '-qam', 'main grows a at the top')
        git(root, 'checkout', '-q', 'task/B1')
        r = run(root, 'done', 'B1', 'B1: grow a', '--reproduced', 'obvious', env=env)
        out = r.stdout + r.stderr
        check(r.returncode == 1, 'done refuses: the merge with main crosses the cap', out)
        has(out, r'fails merged with the latest main', 'and says it fails merged with the latest main')
        has(out, r'over the line cap', 'with the check\'s own output')
        check('- [ ] **B1**' in (root / 'plan/TODO.md').read_text(), 'B1 stays open: not in the merge queue')
        eq(git(root, 'rev-parse', '--abbrev-ref', 'HEAD'), 'task/B1', 'the session\'s branch is untouched')
        eq(len(a.read_text().splitlines()), 10, 'and its file too')
        eq(git(root, 'worktree', 'list').count('\n'), 0, 'no scratch worktree is left behind')
        log = (root / '.runner/run.log').read_text() if (root / '.runner/run.log').exists() else ''
        eq(done_premerge.counts(log)['caught'], 1, 'the run log counts one failure caught before the queue')


def test_conflict_goes_back():
    print('F856: a conflict with main goes back to the session, naming the file')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        git(root, 'checkout', '-q', '-b', 'task/B2')
        a = root / 'a.py'
        a.write_text('x0 = "task"\n' + ''.join(a.read_text().splitlines(True)[1:]), encoding='utf-8')
        git(root, 'commit', '-qam', 'B2: x0')
        git(root, 'checkout', '-q', 'main')
        a.write_text('x0 = "main"\n' + ''.join(a.read_text().splitlines(True)[1:]), encoding='utf-8')
        git(root, 'commit', '-qam', 'main x0')
        git(root, 'checkout', '-q', 'task/B2')
        r = run(root, 'done', 'B2', 'B2: x0', '--reproduced', 'obvious', env=env)
        out = r.stdout + r.stderr
        check(r.returncode == 1, 'done refuses', out)
        has(out, r'conflicts with the latest main.*Conflicting files: a\.py$', 'and names the file')


def test_clean_merge_goes_on():
    print('F856: work that still passes merged with main finishes as before')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        git(root, 'checkout', '-q', '-b', 'task/B2')
        (root / 'b.py').write_text('b = 1\n', encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-qm', 'B2: b')
        git(root, 'checkout', '-q', 'main')
        (root / 'c.py').write_text('c = 1\n', encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-qm', 'main gains c')
        git(root, 'checkout', '-q', 'task/B2')
        r = run(root, 'done', 'B2', 'B2: small', '--reproduced', 'obvious', env=env)
        out = r.stdout + r.stderr
        check(r.returncode == 0, 'done finishes', out)
        has(out, r'tried on the latest main before the merge queue: passed', 'after trying it on main')


def test_counts():
    print('F856: counts reads repairs and caught failures off a run log')
    text = ('=== 2026-12-26T05:01:17 B1: the merge fails the gate — handing it to a repair session\n'
            '=== 2026-12-26T05:02:17 B2: caught before the merge queue; sent back to its session\n')
    eq(done_premerge.counts(text), {'repairs': 1, 'caught': 1}, 'one of each')


def test_importer_suite_caught():
    print('B1331: a change to a.py breaks the suite of b.py, which imports it: the check picks suites as the '
          'merge gate does, and the task never enters the queue (main has not moved)')
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t))
        (root / 'b.py').write_text('from a import x0\n', encoding='utf-8')
        (root / 'test_a.py').write_text('import a\n', encoding='utf-8')
        (root / 'test_b.py').write_text('import b\n', encoding='utf-8')
        # done's own check runs only the suite of the changed file; the gate's test_since runs every suite
        (root / 'runner.toml').write_text('[run]\nmode = "careful"\nremote = false\nreview = false\n'
                                          'test = "python3 test_a.py && python3 test_b.py"\n'
                                          'affected_tests = "python3 test_a.py"\n'
                                          'test_since = "python3 test_a.py && python3 test_b.py"\n',
                                          encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-qm', 'b imports a')
        git(root, 'checkout', '-q', '-b', 'task/B1')
        (root / 'a.py').write_text('y = 1\n', encoding='utf-8')
        git(root, 'commit', '-qam', 'B1: drop x0 from a')
        r = run(root, 'done', 'B1', 'B1: drop x0', '--reproduced', 'obvious', env=env)
        out = r.stdout + r.stderr
        check(r.returncode == 1, 'done refuses: the suite of b, which imports a, fails', out)
        has(out, r'ImportError|cannot import', 'with the failing suite\'s output')
        check('- [ ] **B1**' in (root / 'plan/TODO.md').read_text(), 'B1 stays open: not in the merge queue')


if __name__ == '__main__':
    raise SystemExit(report([test_counts, test_main_pushes_over_cap, test_conflict_goes_back, test_clean_merge_goes_on, test_importer_suite_caught]))
