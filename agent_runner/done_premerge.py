"""F856: before a finished task enters the merge queue, `done` tries it on the latest main.

A task passes its tests on the base it started from, then fails in the merge queue on what main gained meanwhile
(a file over its line cap, a new setting with no docs, another task's new tests), and a repair session with no
context starts over. So `done` builds the merge of the work (committed or not) with the latest main in a scratch
worktree, without touching the task's branch, and runs there the quick checks on the task's own files:
`[run] test_since` with `{base}` the main tip (the suites that cover the task's files), else `[run] affected_tests`
with them. A conflict or a failing check goes back to the session that did the work, which still has its context.
Nothing to do when main has not moved since the branch left it, or when neither setting is set.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
from pathlib import Path

from agent_runner.config import cfg
from agent_runner.gitops import git, shared_name, shell

CAUGHT = 'caught before the merge queue'  # the run log's words for a failure sent back to the session
CLEAN = 'tried on the latest main before the merge queue: passed'


def work_commit(cwd: Path) -> str:
    """A commit of the worktree as it is (HEAD plus staged, unstaged and untracked work); HEAD when it is clean.
    Built with a scratch index, so the session's index and files stay as they are."""
    if not git('status', '--porcelain', cwd=cwd).stdout.strip():
        return git('rev-parse', 'HEAD', cwd=cwd).stdout.strip()
    fd, idx = tempfile.mkstemp(prefix='premerge-index-')
    os.close(fd)
    os.unlink(idx)
    env = {**os.environ, 'GIT_INDEX_FILE': idx}
    try:
        git('read-tree', 'HEAD', cwd=cwd, env=env)
        git('add', '-A', cwd=cwd, env=env)
        tree = git('write-tree', cwd=cwd, env=env).stdout.strip()
    finally:
        Path(idx).unlink(missing_ok=True)
    return git('commit-tree', tree, '-p', 'HEAD', '-m', 'work in progress (premerge)', cwd=cwd).stdout.strip()


def check_cmd(c, main_tip: str, files: list[str]) -> str:
    """The quick checks' command for the merged tree, or '' when the project sets none."""
    if t := c.run.get('test_since', ''):
        return t.replace('{base}', main_tip)
    if t := c.run.get('affected_tests', ''):
        from agent_runner.done import affected_cmd
        return affected_cmd(t, files) if files else ''
    return ''


def premerge(cwd: Path, tid: str) -> tuple[bool, str]:
    """(passed, what to say): the work merged with the latest main, and the quick checks run on it."""
    c = cfg(cwd)
    main = shared_name(cwd, c.push_remote or 'origin', default=None)
    tip = main and git('rev-parse', '--verify', '-q', f'{main}^{{commit}}', cwd=cwd).stdout.strip()
    if not tip:
        return True, ''
    work = work_commit(cwd)
    if not work or not git('merge-base', '--is-ancestor', work, tip, cwd=cwd).returncode:
        return True, ''  # nothing of its own (or already on main)
    if not git('merge-base', '--is-ancestor', tip, work, cwd=cwd).returncode:
        # Main has not moved. Done's own gate covered it only when that was the whole `test`; a narrower
        # done_test / affected_tests misses suites that import the changed files, which the merge gate's
        # test_since runs (B1331), so run test_since on the work itself.
        narrow = c.run.get('done_test') or c.run.get('affected_tests')
        if not (narrow and c.run.get('test_since')):
            return True, ''
        return _try(c, cwd, tid, main, tip, work, work)
    m = git('merge-tree', '--write-tree', '--name-only', work, tip, cwd=cwd)
    if m.returncode:
        lines = m.stdout.splitlines()
        names = []
        for l in lines[1:]:  # --name-only: the tree, the conflicted files, a blank line, then messages
            if not l.strip():
                break
            names.append(l.strip())
        return False, (f'{tid} conflicts with the latest {main}: merge it into your branch '
                       f'(`git merge {main}`), resolve, and run done again. Conflicting files: '
                       f'{", ".join(names[:10]) or "see git merge"}')
    tree = m.stdout.strip().splitlines()[0]
    merged = git('commit-tree', tree, '-p', work, '-p', tip, '-m', f'{tid}: premerge with {main}', cwd=cwd).stdout.strip()
    return _try(c, cwd, tid, main, tip, work, merged)


def _try(c, cwd: Path, tid: str, main: str, tip: str, work: str, merged: str) -> tuple[bool, str]:
    """Run the quick checks on `merged` in a scratch worktree, with the suites picked as the merge gate picks them."""
    files = git('diff', '--name-only', f'{tip}...{work}', cwd=cwd).stdout.split()
    cmd = check_cmd(c, tip, files)
    if not cmd or not merged:
        return True, ''
    scratch = Path(tempfile.mkdtemp(prefix=f'premerge-{tid}-'))
    wt = scratch / 'wt'
    try:
        if git('worktree', 'add', '--detach', str(wt), merged, cwd=cwd).returncode:
            return True, 'could not make a scratch worktree to try it on the latest main; the merge queue tests it'
        rc, out = shell(cmd, wt, {**os.environ, 'AGENT_RUNNER_CHANGED': '\n'.join(files)}, c.run['command_timeout'])
    finally:
        git('worktree', 'remove', '--force', str(wt), cwd=cwd)
        shutil.rmtree(scratch, ignore_errors=True)
    if rc is None:
        return True, f'trying it on the latest main ran past [run] command_timeout; the merge queue tests it'
    if rc == 0:
        return True, CLEAN
    tail = '\n'.join((out or '').strip().splitlines()[-15:])
    return False, (f'{tail}\n\n{tid} passes on its own base but fails merged with the latest {main} (`{cmd}`). '
                   f'Merge {main} into your branch (`git merge {main}`), fix it, and run done again.')


def run(cwd: Path, tid: str) -> int:
    """`done`'s step: 0 to go on to the merge queue, 1 when the session must fix the merge first.
    Each outcome is a line in the run log, so its repairs can be counted before and after (merge_health)."""
    if os.environ.get('AGENT_RUNNER_NO_PREMERGE'):
        return 0
    ok, said = premerge(cwd, tid)
    if not said:
        return 0
    line = f'{tid}: {said.splitlines()[0]}' if ok else f'{tid}: {CAUGHT}; sent back to its session'
    try:  # the run's log (done runs outside the run's process, so straight to the file)
        import datetime as dt
        with open(cfg(cwd).notes('run.log'), 'a', encoding='utf-8') as f:
            f.write(f'=== {dt.datetime.now().isoformat(timespec="seconds")} {line}\n')
    except OSError:
        pass
    print(said, **({} if ok else {'file': __import__('sys').stderr}))
    return 0 if ok else 1


CAUGHT_RE = re.compile(re.escape(CAUGHT))
REPAIR_RE = re.compile(r'handing it to a repair session')


def counts(text: str) -> dict:
    """From a run log: merges handed to a repair session, and failures caught before the queue (F856)."""
    return {'repairs': len(REPAIR_RE.findall(text)), 'caught': len(CAUGHT_RE.findall(text))}
