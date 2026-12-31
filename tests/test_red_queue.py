"""F790: a gate failing on the shared branch itself holds merge-queue entries for one critical fix, never parks
them; a follow-up filed on a parked branch still reaches the shared plan (agent_runner/red_queue.py)."""
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402


def git(d, *a):
    r = subprocess.run(['git', *a], cwd=str(d), capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r.stdout


def task(d, tid, files):
    git(d, 'branch', f'task/{tid}', 'main')
    git(d, 'checkout', '-q', f'task/{tid}')
    for f, s in files.items():
        (d / f).write_text(s)
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', f'{tid} work')
    git(d, 'checkout', '-q', 'main')


def project(name: str, gate: bool = False) -> Path:
    top = Path(tempfile.mkdtemp())
    d = top / name
    d.mkdir()
    git(d, 'init', '-q', '-b', 'main')
    git(d, 'config', 'user.email', 't@t')
    git(d, 'config', 'user.name', 't')
    (d / 'plan').mkdir()
    (d / 'plan/TODO.md').write_text('# TODO\n\n### Next\n\n' + ''.join(
        f'- [ ] **{t}** {t} work\n' for t in ('Q1', 'Q2')), encoding='utf-8')
    (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
    # main's own test fails while RED is there (a date-dependent test, say)
    (d / 'check.py').write_text('import os, sys\nif os.path.exists("RED"):\n'
                                '    print("FAILED: daily_doubles_picks")\n    sys.exit(1)\n')
    (d / 'RED').write_text('x\n')
    if gate:  # B1168: a gate that loops over suites, with no [run] failures/retest set
        (d / 'tests').mkdir()
        # its failure line differs run to run (a temp path, say), as real suites' do
        (d / 'tests/test_x.py').write_text('import os, sys, tempfile\nif os.path.exists("RED"):\n'
                                           '    print("FAIL in", tempfile.mktemp())\n    sys.exit(1)\n')
        (d / 'tests/test_y.py').write_text('import sys\nsys.exit(0)\n')
        (d / 'runner.toml').write_text(
            '[run]\ntest = \'for t in tests/test_*.py; do echo "== $t"; python3 "$t" || '
            '{ echo "FAILED or timed out: $t"; exit 1; }; done\'\nmin_free_gb = 0\ntest_runs = 2\nremote = false\n'
            f'repair_merges = false\nmerge_queue = true\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    else:
      (d / 'runner.toml').write_text(
        f'[run]\ntest = "python3 check.py"\nmin_free_gb = 0\ntest_runs = 2\nremote = false\nrepair_merges = false\n'
        f'failures = \'^FAILED: (\\S+)\'\nretest = "python3 check.py"\n'
        f'merge_queue = true\nhome = "{(top / "home").as_posix()}"\n', encoding='utf-8')
    (d / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    git(d, 'add', '-A')
    git(d, 'commit', '-q', '-m', 'start')
    return d


def fixer(d: Path, found: list, stop: threading.Event, word: str = 'daily_doubles_picks'):
    """Plays the fix task landing: once a fix task is filed on main, main is made green and the fix ticked."""
    # No wall-clock deadline (a loaded machine is slow to file the fix): it runs until the test sets stop.
    # The runner commits to the same checkout meanwhile, so a git step that meets its index.lock or a
    # changed TODO.md is tried again from the top rather than killing this thread (T278).
    # T283: the fix lands holding state.LANDING, as a real landing does, so the runner never commits or merges in
    # the checkout halfway through it (its F800 step once committed the half-written tick, and the retry then found
    # no open fix and never said so). Each step is idempotent, and it ends only once main itself is green and ticked.
    from agent_runner import red_queue, state as S
    fix, waited = None, False
    while not stop.is_set():
        try:
            if fix is None:
                if m := re.search(r'- \[ \] \*\*(B\d+)\*\* .*' + re.escape(word), git(d, 'show', 'main:plan/TODO.md')):
                    fix = m.group(1)
            if fix is not None:
                if not waited:
                    # T283: every entry is held for the fix before it lands. A gate that ran on the red tip and
                    # is checked after the fix landed sees main green and parks the entry (a race in the
                    # product, filed apart), so a fixed sleep here made 'nothing parked' fail under load.
                    if len(red_queue.WAITING) < 2:
                        time.sleep(0.2)
                        continue
                    waited = True
                with S.LANDING:
                    if (d / 'RED').exists():
                        (d / 'RED').unlink()
                    git(d, 'rm', '-q', '--cached', '--ignore-unmatch', 'RED')
                    p = d / 'plan/TODO.md'
                    p.write_text(git(d, 'show', 'HEAD:plan/TODO.md').replace(
                        f'- [ ] **{fix}**', f'- [x] **{fix}**'), encoding='utf-8')
                    git(d, 'add', 'plan/TODO.md')
                    if git(d, 'diff', '--cached', '--name-only').strip():
                        git(d, 'commit', '-q', '-m', f'{fix}: main green again')
                tree = git(d, 'ls-tree', '--name-only', 'main').split()
                if 'RED' not in tree and f'- [x] **{fix}**' in git(d, 'show', 'main:plan/TODO.md'):
                    found.append(fix)
                    return
        except (AssertionError, OSError):
            pass
        time.sleep(0.3)


def t_red_main_holds_not_parks():
    from unittest import mock
    from agent_runner import loop, red_queue, runner as RR
    red_queue.POLL = 0.5
    d = project('redq')
    task(d, 'Q1', {'q1.txt': 'ok\n'})
    task(d, 'Q2', {'q2.txt': 'ok\n'})
    RR.init(d)
    found, stop = [], threading.Event()
    th = threading.Thread(target=fixer, args=(d, found, stop), daemon=True)
    th.start()
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    for t in ('Q1', 'Q2'):
        run.merge_in(t, 0, '(unknown)')
    for t in run.merging:
        t.join(300)
    stop.set()
    check(not any(t.is_alive() for t in run.merging), 'every merge thread ended')
    eq(len(found), 1, 'a fix task was filed on main')
    todo = git(d, 'show', 'main:plan/TODO.md') + git(d, 'show', 'main:plan/DONE.md')
    eq(len(re.findall(r'daily_doubles_picks.*\| test:', todo)), 1, 'one fix task for the test, however many met it')
    check('(follow-up, critical)' in todo, 'the fix is critical')
    branches = git(d, 'branch', '--format=%(refname:short)').split()
    check(not any(b.startswith('wip/') for b in branches), 'nothing parked', branches)
    files = git(d, 'ls-files').split()
    check('q1.txt' in files and 'q2.txt' in files, 'both landed once the fix was in')
    said = (d / '.runner/run.log').read_text(encoding='utf-8')
    check('not parked' in said, 'the log says it waits for the fix', said[-800:])


def t_carry_filed():
    from agent_runner import red_queue, runner as RR
    d = project('carry')
    git(d, 'checkout', '-q', '-b', 'wip/Q1')
    p = d / 'plan/TODO.md'
    p.write_text(p.read_text(encoding='utf-8') + '- [ ] **B9** (follow-up, critical) fix the date test\n',
                 encoding='utf-8')
    git(d, 'commit', '-q', '-am', 'repair: file B9')
    git(d, 'checkout', '-q', 'main')
    RR.init(d)
    got = red_queue.carry_filed('Q1', 'wip/Q1', 'main')
    eq(len(got), 1, 'the follow-up filed on the parked branch is copied')
    text = git(d, 'show', 'main:plan/TODO.md')
    check('fix the date test' in text and 'filed as B9 on task/Q1' in text, 'onto main\'s plan, committed', text)
    eq(red_queue.carry_filed('Q1', 'wip/Q1', 'main'), [], 'not twice')


def t_gate_names_no_retest():
    """B1168: with [run] failures/retest unset, the suites named 'FAILED or timed out: X' are rerun alone."""
    from unittest import mock
    from agent_runner import loop, red_queue, runner as RR
    red_queue.POLL = 0.5
    d = project('redg', gate=True)
    task(d, 'Q1', {'q1.txt': 'ok\n'})
    task(d, 'Q2', {'q2.txt': 'ok\n'})
    RR.init(d)
    found, stop = [], threading.Event()
    th = threading.Thread(target=fixer, args=(d, found, stop, 'tests/test_x.py'), daemon=True)
    th.start()
    run = loop.Run(mock.Mock(), 1, False, 'main', '', 30, 20, 5)
    for t in ('Q1', 'Q2'):
        run.merge_in(t, 0, '(unknown)')
    for t in run.merging:
        t.join(300)
    stop.set()
    eq(len(found), 1, 'one fix task filed for tests/test_x.py')
    branches = git(d, 'branch', '--format=%(refname:short)').split()
    check(not any(b.startswith('wip/') for b in branches), 'nothing parked', branches)
    files = git(d, 'ls-files').split()
    check('q1.txt' in files and 'q2.txt' in files, 'both landed once the fix was in')


def t_branch_moved_during_check():
    """B1255: the shared branch fixed while its check ran (a fix landing then) files no new fix on the new tip."""
    from agent_runner import red_queue, runner as RR
    d = project('redm')
    RR.init(d)
    w = d.parent / 'wt'
    git(d, 'worktree', 'add', '-q', '--detach', str(w), 'main')
    real = red_queue.fails_on_branch
    calls = []

    def moving(dd, branch, out, env):
        r = real(dd, branch, out, env)
        if not calls:  # the fix lands on main while this check ran on the old tip
            git(d, 'rm', '-q', 'RED')
            git(d, 'commit', '-q', '-m', 'fix lands')
        calls.append(r)
        return r
    red_queue.fails_on_branch = moving
    try:
        fix = red_queue.check('Q1', 'main', w, 'FAILED: daily_doubles_picks\n')
    finally:
        red_queue.fails_on_branch = real
    eq(fix, '', 'nothing held: main passes once the fix landed')
    todo = git(d, 'show', 'main:plan/TODO.md')
    check('daily_doubles_picks' not in todo, 'no fix filed against the new tip', todo)


TESTS = [t_carry_filed, t_red_main_holds_not_parks, t_gate_names_no_retest, t_branch_moved_during_check]


def each_alone() -> int:
    """T287: each scenario in a fresh interpreter. In one process the merge queue's driver thread of one scenario
    (`merge-queue:main`, idle for up to 30 ticks before it ends) and the module globals (state.C and ROOT,
    red_queue.WAITING, merge.LANDED, the queues in merge_run._RUNS) lived on into the next scenario's project, so
    under load one scenario's leftovers could act on the next one's checkout."""
    bad = []
    for t in TESTS:
        print(f'--- {t.__name__}', flush=True)
        if subprocess.run([sys.executable, __file__, t.__name__]).returncode:
            bad.append(t.__name__)
    check(not bad, 'every scenario passed in its own interpreter', bad)
    return report([])


if __name__ == '__main__':
    if len(sys.argv) > 1:
        sys.exit(report([t for t in TESTS if t.__name__ in sys.argv[1:]]))
    sys.exit(each_alone())
