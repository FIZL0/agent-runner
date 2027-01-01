"""F102: the runner tools a slot's agent uses on Claude Code: `run finish`, `run ask` and the git fence.

    run finish "summary"    the task is done (after `done`): the summary is recorded and the Stop hook ends
                            the session at once, instead of waiting out the idle time
    run ask "question"      a question only a person can answer: the run parks the task under Needs you, and
                            the person's answer resumes this same session as its next message

Both leave the slot's end mark, `<notes>/slot<N>.end` ({how: finish|ask, tid, text}); the Stop hook ends the
session when it sees one, and the run reads it when the session has ended (`take_end`): a finish's summary goes to
the run log, an ask parks the task (`loop.park_asked`).

The git fence is a PreToolUse hook every slot gets through --settings (`fence_hook`): it denies `git push`,
`git reset --hard`, `git clean` and `git checkout -- .`, and an Edit or Write outside the slot's worktree.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import sys
from pathlib import Path

__all__ = ['cmd_finish', 'cmd_ask', 'end_mark', 'take_end', 'ended', 'fence', 'fence_hook']


def end_mark(slot: str | int | None = None, c=None) -> Path | None:
    """The slot's end mark (`AGENT_RUNNER_SLOT` when no slot is given), or None outside a slot. `c` is the run's
    config (the run passes its own); left out, the one of the folder this runs in, a slot's worktree."""
    from agent_runner.config import cfg
    slot = slot if slot is not None else os.environ.get('AGENT_RUNNER_SLOT')
    return (c or cfg()).notes(f'slot{slot}.end') if slot not in (None, '') else None


def ended(slot: str | int | None = None, c=None) -> bool:
    """This slot's agent ran `finish` or `ask`: its session is to end at once."""
    try:
        return bool((m := end_mark(slot, c)) and m.exists())
    except SystemExit:  # no repository (a hook in an odd place): nothing to end
        return False


def take_end(slot: int, c=None) -> dict:
    """The slot's end mark, read and removed: {} when there is none (or it cannot be read)."""
    m = end_mark(slot, c)
    if not m or not m.exists():
        return {}
    try:
        d = json.loads(m.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    m.unlink(missing_ok=True)
    return d if isinstance(d, dict) else {}


def task_here(cwd: Path | str | None = None) -> str:
    """The task this worktree is on, from its branch task/<ID>; '' on any other branch."""
    from agent_runner.gitops import git
    b = git('branch', '--show-current', cwd=Path(cwd or os.getcwd())).stdout.strip()
    return b.removeprefix('task/') if b.startswith('task/') else ''


def _write_end(how: str, tid: str, text: str) -> Path | None:
    m = end_mark()
    if m is None:
        return None
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text(json.dumps({'how': how, 'tid': tid, 'text': text,
                             'at': dt.datetime.now().isoformat(timespec='seconds')}), encoding='utf-8')
    return m


def done_running_mark(slot: str | int | None = None, c=None) -> Path | None:
    """B1309: the file a slot's `done` holds while it runs ({pid}); `finish` waits for it to go."""
    from agent_runner.config import cfg
    slot = slot if slot is not None else os.environ.get('AGENT_RUNNER_SLOT')
    return (c or cfg()).notes(f'slot{slot}.doing') if slot not in (None, '') else None


def mark_done_running(m: Path | None = None) -> None:
    """B1309: called at the start of `done` in a slot: leaves its pid in the mark, removed when it exits."""
    import atexit
    try:
        m = m or done_running_mark()
    except SystemExit:
        return
    if m is None:
        return
    m.parent.mkdir(parents=True, exist_ok=True)
    pid = os.getpid()
    m.write_text(str(pid), encoding='utf-8')

    def clear():
        try:
            if m.read_text(encoding='utf-8').strip() == str(pid):
                m.unlink()
        except OSError:
            pass
    atexit.register(clear)


def done_running_pid(m: Path | None) -> int:
    """B1309: the pid of this slot's `done` still running, or 0 (no mark, or its process is gone)."""
    try:
        pid = int(m.read_text(encoding='utf-8').strip()) if m and m.exists() else 0
    except (OSError, ValueError):
        return 0
    if pid <= 0:
        return 0
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return 0
    except PermissionError:
        pass
    return pid


def wait_done(m: Path | None, limit: float, poll: float = 2.0) -> int:
    """B1309: wait up to `limit` seconds for this slot's running `done` to end; its pid when it still runs, else 0."""
    import time
    end = time.monotonic() + limit
    pid = done_running_pid(m)
    if pid:
        print(f'run finish: `done` of this slot is still running (pid {pid}): waiting for it to end.', file=sys.stderr)
    while pid and time.monotonic() < end:
        time.sleep(poll)
        pid = done_running_pid(m)
    return pid


def cmd_finish(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog='run finish', description='End this session now: the task is done (run it '
                                 'after `done`, or `done --blocked`). The summary goes to the run log.')
    ap.add_argument('summary', help='one line: what the session did')
    a = ap.parse_args(argv)
    if not os.environ.get('AGENT_RUNNER_SLOT'):
        print('run finish: not in a runner slot, so there is no session to end. Summary noted here only:\n'
              f'  {a.summary}')
        return 0
    from agent_runner.config import RUNNER, finished_mark
    from agent_runner.gitops import git
    try:
        running = done_running_mark()
    except SystemExit:
        running = None
    if pid := wait_done(running, float(os.environ.get('AGENT_RUNNER_FINISH_WAIT', '540'))):
        print(f'run finish: refused: `done` of this slot is still running (pid {pid}); ending the session now would '
              'lose its commit. Wait for that background command to end, then run finish again.', file=sys.stderr)
        return 1
    tid = ''
    done = (m := finished_mark()) and m.exists()  # this slot's `done` succeeded
    if not done and (tid := task_here()):
        from agent_runner.done import tested_tick
        if tested_tick(tid):  # B172: `done` succeeded, its mark was lost: put it back for the run to read
            m.touch()
            done = True
    if not done and tid:  # B156: else the session ends with its task open, nothing under Needs you
        print(f'run finish: refused: `done` has not run for {tid}, so the session goes on. Run `{RUNNER} done {tid} '
              '"<commit message>"` first (add --blocked "<why + what would unblock it>" when you are stuck), then '
              f'finish. When only a person can answer what you need, run `{RUNNER} ask "<question>"` instead.',
              file=sys.stderr)
        return 1
    if not done and git('status', '--porcelain', cwd=Path.cwd()).stdout.strip():
        print('run finish: `done` has not run, and this worktree has uncommitted changes: they would be left '
              'behind. Run `done <ID> "<msg>"` (or `--blocked "<why>"`) first, then finish.', file=sys.stderr)
        return 1
    _write_end('finish', task_here(), a.summary)
    if tid := tid or task_here():  # F509: the write-up stays with the task, past log rotation
        from agent_runner.config import cfg
        from agent_runner.done import keep_writeup
        keep_writeup(cfg(), tid, a.summary)
    print('finished: this session ends when you stop now. Say nothing more.')
    return 0


def cmd_ask(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog='run ask', description='Ask the person a question only they can answer: the '
                                 'task is parked under Needs you, and their answer resumes this session.')
    ap.add_argument('question', help='the question, one short sentence in plain words, with what '
                    'you recommend; longer goes in <notes>/asks/ID.json')
    ap.add_argument('--own-words', action='store_true',
                    help='B1297a: the answer is the person\'s own words (a name, a value), so no answer options')
    a = ap.parse_args(argv)
    q = ' '.join(a.question.split())
    if not q:
        print('run ask: the question is empty', file=sys.stderr)
        return 2
    if not os.environ.get('AGENT_RUNNER_SLOT'):
        print('run ask: not in a runner slot. Ask the person directly, or block the task with '
              '`done <ID> "<msg>" --blocked "DECIDE: <question>"`.', file=sys.stderr)
        return 2
    if not (tid := task_here()):
        print('run ask: this worktree is not on a task/<ID> branch, so there is no task to park', file=sys.stderr)
        return 2
    from agent_runner import asks  # B1297a: 2 to 4 answer options, one recommended, or --own-words
    from agent_runner.config import cfg
    if why := asks.options_refusal(q, asks.ask_file(tid, cfg()), 'run ask', a.own_words, decide_only=False):
        print(why, file=sys.stderr)
        return 2
    _write_end('ask', tid, q)
    print(f'asked: {q}\nStop now. The session ends, {tid} is parked under Needs you with your worktree as it is, and '
          'the person\'s answer comes back as the next message of this session.')
    return 0


# --- the git fence ---------------------------------------------------------------

EDIT_TOOLS = {'Edit': 'file_path', 'Write': 'file_path', 'MultiEdit': 'file_path', 'NotebookEdit': 'notebook_path'}
FENCE_TOOLS = 'Bash|' + '|'.join(EDIT_TOOLS)  # the hook's matcher
SEPARATORS = {';', '&&', '||', '|', '&', '(', ')', ';;', '|&'}
GIT_ARG_OPTS = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--exec-path', '--config-env'}


def _within(p: Path, root: Path | None) -> bool:
    if root is None:
        return False
    try:
        p.relative_to(root)
        return True
    except ValueError:
        return False


def _real(p: str | Path, cwd: Path) -> Path:
    p = Path(os.path.expanduser(str(p)))
    return Path(os.path.realpath(p if p.is_absolute() else cwd / p))


def _tokens(cmd: str) -> list[str]:
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=';&|()')
        lex.whitespace_split = True
        return list(lex)
    except ValueError:  # an open quote: read it word by word all the same
        return cmd.split()


def _git_calls(cmd: str, cwd: Path):
    """(directory, subcommand, its arguments) for each `git` call in a shell command: `cd DIR` and `git -C DIR`
    move the directory. Quoted text is one word, so a commit message that says "git push" is not a call."""
    toks, here = _tokens(cmd), cwd
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == 'cd' and i + 1 < len(toks) and toks[i + 1] not in SEPARATORS:
            here = _real(toks[i + 1], here)
            i += 2
            continue
        if t == 'git' or t.endswith('/git'):
            where, j = here, i + 1
            while j < len(toks) and toks[j].startswith('-'):
                opt = toks[j]
                if opt in GIT_ARG_OPTS and j + 1 < len(toks):
                    if opt == '-C':
                        where = _real(toks[j + 1], where)
                    j += 2
                    continue
                j += 1
            k = j + 1
            while k < len(toks) and toks[k] not in SEPARATORS:
                k += 1
            if j < len(toks) and toks[j] not in SEPARATORS:
                yield where, toks[j], toks[j + 1:k]
            i = k
            continue
        i += 1


def _rm_on_variable(command: str) -> str | None:
    """B1110: the first `rm`/`mv` in a shell command whose path holds a `$VAR`, or None."""
    try:
        lex = shlex.shlex(command, posix=False, punctuation_chars=';&|')
        lex.whitespace_split = True
        words = list(lex)
    except ValueError:
        return None
    seg: list[str] = []
    for w in words + [';']:
        if w and set(w) <= set(';&|'):
            if seg and seg[0] in ('rm', 'mv', 'sudo') and any('$' in a and not a.startswith("'") for a in seg[1:]):
                return ' '.join(seg)
            seg = []
        else:
            seg.append(w)
    return None


def own_journal(f: Path, journal: Path | None, task: str) -> bool:
    """B1112: `f` is in the slot's own task journal folder: <journal>/<date>-<ID>-<slug>/ (or <journal>/<ID>/)."""
    if not task or not _within(f, journal) or f == journal:
        return False
    top = f.relative_to(journal).parts[0]
    # B1127: `task` may list a combined session's tasks, comma-separated: each one's folder is its own
    return any(top == t or re.fullmatch(rf'\d{{4}}-\d{{2}}-\d{{2}}-{re.escape(t)}(-.*)?', top) is not None
               for t in task.split(',') if t)


def fence(tool: str, tool_input: dict, cwd: str | Path, worktree: str | Path | None, root: str | Path,
          slots_dir: str | Path, notes: str | Path, push: bool, journal: str | Path | None = None,
          task: str = '') -> str | None:
    """Why the git fence denies this tool call, or None to let it run.

    Denied: `git push` in this project (its main checkout or any slot; elsewhere too while `[git] push` is off),
    `git reset --hard`, `git clean` (but `-n`), `git checkout -- .`/`git checkout .`; an Edit or Write in another
    slot or in the main checkout (but its notes folder, where asks and pick sheets go). An edit outside the
    project (a sibling repository the task needs, the scratchpad) is let through: the brief allows that work."""
    cwd = _real(cwd or '.', Path('/'))
    root, slots, notes_dir = _real(root, cwd), _real(slots_dir, cwd), _real(notes, cwd)
    own = _real(worktree, cwd) if worktree else None
    if own is None and _within(cwd, slots):  # a merge-worktree session: the folder of slots_dir it is in
        own = slots / cwd.relative_to(slots).parts[0] if cwd != slots else None
    if tool in EDIT_TOOLS:
        p = (tool_input or {}).get(EDIT_TOOLS[tool])
        if not p:
            return None
        f = _real(p, cwd)
        if _within(f, own) or (journal and own_journal(f, _real(journal, cwd), task)):
            return None
        if _within(f, slots) or (_within(f, root) and not _within(f, notes_dir)):
            return (f'the git fence: {f} is outside your worktree ({own or "none"}). Change files only in your '
                    f'worktree; the main checkout and the other slots belong to other work.')
        return None
    if tool != 'Bash':
        return None
    var_path = _rm_on_variable((tool_input or {}).get('command', ''))
    if var_path:
        return (f'the shell fence: `{var_path}` removes or moves a path built from a shell variable, which stops on '
                'a "dangerous rm" prompt nobody answers. Write it again with a literal absolute path, one plain command.')
    for where, sub, args in _git_calls((tool_input or {}).get('command', ''), cwd):
        if sub == 'push' and (not push or any(_within(where, r) for r in (own, root, slots))):
            from agent_runner import no_push
            if no_push.active():
                return f'the git fence: no `git push`: {no_push.REFUSED}.'
            return ('the git fence: no `git push` here. `run done` pushes your task branch; the runner pushes '
                    'the merge.')
        if sub == 'reset' and '--hard' in args:
            return 'the git fence: no `git reset --hard`: it destroys work. Commit, or make a new commit that undoes it.'
        if sub == 'clean' and not any(a in ('-n', '--dry-run') or re.match(r'-[a-zA-Z]*n', a) for a in args):
            return 'the git fence: no `git clean`: it deletes files for good. Delete only paths you name in full.'
        if sub == 'checkout' and '.' in args:
            return 'the git fence: no `git checkout -- .`: it throws away every uncommitted change.'
        if sub in MAIN_STAGING and own is not None and main_checkout_call(where, root, slots, own):
            # F935 (R238/R255): `git add` has no git hook, so a slot session's staging in the main checkout
            # is refused here, before it runs; F934's pre-commit hook still refuses the commit.
            return (f'the git fence: no `git {sub}` in the main checkout ({root}): it stages work there that '
                    f'belongs in your worktree ({own}). Run it in your worktree.')
        if sub in GIT_WRITERS and own is not None and _foreign(where, own, root, slots, notes_dir):
            return (f'the git fence: no `git {sub}` in {where}: it is outside your worktree ({own or "none"}). '
                    'Work only in your worktree; the main checkout and the other slots belong to other work.')
    target = own and _bash_write_target((tool_input or {}).get('command', ''), cwd, own, root, slots, notes_dir)
    if target:
        return (f'the git fence: this command writes {target}, outside your worktree ({own or "none"}). Change '
                'files only in your worktree; the main checkout and the other slots belong to other work.')
    return None


# B1376: git subcommands that change a worktree or its index, and the shell's writes to a path
GIT_WRITERS = {'apply', 'add', 'checkout', 'restore', 'stash', 'rm', 'mv', 'commit', 'merge', 'am', 'cherry-pick',
               'switch', 'revert', 'rebase', 'reset', 'pull'}


def _foreign(p: Path, own: Path | None, root: Path, slots: Path, notes_dir: Path) -> bool:
    """`p` is in the main checkout (but its notes folder) or in a slot not this session's own."""
    if _within(p, own):
        return False
    return _within(p, slots) or (_within(p, root) and not _within(p, notes_dir))


def _bash_write_target(cmd: str, cwd: Path, own, root, slots, notes_dir) -> Path | None:
    """B1376: the first absolute path in the main checkout or another slot that a redirect, `cp`, `mv`, `tee` or
    `sed -i` in a shell command writes to, or None."""
    toks = _tokens(cmd)
    segs, seg = [], []
    for t in toks + [';']:
        if t in SEPARATORS:
            segs.append(seg)
            seg = []
        else:
            seg.append(t)
    for seg in segs:
        targets = []
        words = []
        i = 0
        while i < len(seg):
            t = seg[i]
            m = re.match(r'^\d*(>>?|&>>?)(.*)$', t)
            if m:
                if m.group(2):
                    targets.append(m.group(2))
                elif i + 1 < len(seg):
                    targets.append(seg[i + 1])
                    i += 1
                i += 1
                continue
            if re.match(r'^\d*<', t):  # an input redirect: skip its file
                i += 1 if t.lstrip('0123456789<') else 2
                continue
            words.append(t)
            i += 1
        if words:
            head = words[0].rsplit('/', 1)[-1]
            args = [a for a in words[1:] if not a.startswith('-')]
            if head in ('cp', 'mv', 'install') and args:
                targets.append(args[-1])
            elif head == 'tee':
                targets += args
            elif head == 'sed' and any(a == '-i' or a.startswith('-i') or a.startswith('--in-place') for a in words[1:]):
                targets += args[1:]
        for t in targets:
            if not t.startswith(('/', '~')) or t.startswith('&'):
                continue
            f = _real(t, cwd)
            if _foreign(f, own, root, slots, notes_dir):
                return f
    return None


MAIN_STAGING = {'add', 'stage', 'commit', 'rm', 'mv', 'apply', 'am', 'merge', 'cherry-pick', 'revert', 'stash'}


def main_checkout_call(where: Path, root: Path, slots: Path, own: Path) -> bool:
    """F935: a git call run in the project's main checkout, not in the slot's own worktree nor another slot."""
    return _within(where, root) and not _within(where, own) and not _within(where, slots)


def fence_hook(argv: list[str]) -> int:
    """The PreToolUse hook: `fence ROOT SLOTS_DIR NOTES PUSH` (PUSH 1 or 0), the tool call as JSON on stdin; prints
    Claude Code's deny decision when `fence` refuses the call. Always exits 0: a broken hook must not stop work."""
    control = argv[4:] == ['control']  # F406f: a control session on the harness loop
    if not control and (len(argv) != 4 or not os.environ.get('AGENT_RUNNER')):
        return 0
    try:
        ev = json.load(sys.stdin)
        if control:
            from agent_runner.control_harness import fence as control_fence
            why = control_fence(ev.get('tool_name', ''), ev.get('tool_input') or {}, ev.get('cwd') or os.getcwd(),
                                argv[0], argv[1], argv[2], argv[3] == '1')
        else:
            wt = os.environ.get('AGENT_RUNNER_WORKTREE')
            journal, task = None, ''
            if ev.get('tool_name') in EDIT_TOOLS:  # B1112: the slot's own task journal may live in the plan
                try:
                    from agent_runner.config import cfg
                    journal = cfg(argv[0]).journal
                    task = os.environ.get('AGENT_RUNNER_TASK') or task_here(wt or ev.get('cwd'))
                    if task and (mates := os.environ.get('AGENT_RUNNER_TASKS')):  # B1127: a combined session's
                        task = ','.join([task, *mates.split(',')])
                except (Exception, SystemExit):
                    journal = None
            why = fence(ev.get('tool_name', ''), ev.get('tool_input') or {}, ev.get('cwd') or os.getcwd(),
                        wt, argv[0], argv[1], argv[2], argv[3] == '1', journal, task)
        if not why:  # F854: no ssh, scp or rsync to an off-limits device
            from agent_runner.off_limits import guard
            why = guard(ev.get('tool_name', ''), ev.get('tool_input') or {}, argv[0])
    except Exception:
        return 0
    if why:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                 'permissionDecisionReason': why}}))
    return 0
