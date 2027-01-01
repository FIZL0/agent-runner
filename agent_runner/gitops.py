"""Pushing finished work, and the one branch that is not pushed by a wrap-up.

The asymmetry everything here serves: an unpushed `task/<ID>` is work that exists on one disk while
nobody watches, so it is always pushed; the shared branch (`main`) is pushed only by the runner, after a
merge that passed the test gate (`[git] push_merge`), so what reaches the remote has been tested.
"""
from __future__ import annotations

import os
import subprocess
from functools import partial
from pathlib import Path

from agent_runner import freeze, git_memo
from agent_runner.config import cfg, main_checkout


def git(*a: str, cwd, **kw) -> subprocess.CompletedProcess:
    """git in `cwd`, its output captured as UTF-8 text (git's own encoding; the locale's on Windows would
    garble names and fail on bytes it cannot map); `kw` goes to `subprocess.run` (env, input, timeout, …)."""
    kw.setdefault('encoding', 'utf-8')
    kw.setdefault('errors', 'replace')
    def run():
        with freeze.git_step(a):
            return subprocess.run(['git', *a], cwd=str(cwd), capture_output=True, text=True, **kw)
    return git_memo.call(a, cwd, kw, run)  # F620: a read-only command asks each read once


def _git(cwd: Path):
    return partial(git, cwd=cwd)


NET_TIMEOUT = 300  # s a push or fetch may take; one that asks for a password fails at once instead


def local_urls(cwd: Path) -> list[str]:
    """`-c url.<absolute>.insteadOf=<relative>` for each remote whose URL is a relative path (`../origin.git`).
    git resolves such a path from wherever it runs, so from a slot's worktree it points nowhere; it was
    written relative to the main checkout, so that is where it is resolved. [] outside a repository."""
    try:
        main = main_checkout(cwd)
    except SystemExit:  # a plan clone's parent folder, say
        return []
    out = []
    for line in _git(cwd)('config', '--get-regexp', r'^remote\..*\.url$').stdout.splitlines():
        url = line.partition(' ')[2]
        if url.startswith(('./', '../')) and (main / url).exists():
            out += ['-c', f'url.{(main / url).resolve()}.insteadOf={url}']
    return out


def _net(cwd: Path):
    """git that talks to the remote: no stdin, no terminal or ssh prompt to wait on, NET_TIMEOUT to answer.
    A push runs under the merge lock, so one that hangs on a passphrase would stop every merge."""
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    if not env.get('GIT_SSH_COMMAND') and not env.get('GIT_SSH') and _git(cwd)('config', 'core.sshCommand').returncode:
        env['GIT_SSH_COMMAND'] = 'ssh -oBatchMode=yes'
    urls = local_urls(cwd)

    def g(*a: str):
        with freeze.git_step(a):
            return run_group(['git', *urls, *a], cwd, env, NET_TIMEOUT)
    return g


def run_group(args: list[str], cwd, env, timeout: float) -> subprocess.CompletedProcess:
    """B1235: run `args` in a process group of its own, and on `timeout` kill the whole group: a child git
    started (a credential helper calling `gh auth status`, a hook) would otherwise keep the output pipes open,
    and waiting on them would never end."""
    p = subprocess.Popen(args, cwd=str(cwd), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', env=env,
                         start_new_session=os.name != 'nt')
    try:
        out, err = p.communicate(timeout=timeout)
        return subprocess.CompletedProcess(args, p.returncode, out, err)
    except subprocess.TimeoutExpired:
        if os.name != 'nt':
            import signal
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
        p.kill()
        try:
            p.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        return subprocess.CompletedProcess(args, 124, '', f'timed out after {timeout}s')


def missing_remote(cwd: Path) -> str | None:
    """`[git] push` when this repository has no remote of that name (a project downloaded without git, say),
    else None: every push then returns '' quietly, so the run and `done` say it once instead (B70)."""
    remote = cfg(cwd).push_remote
    if remote and _git(cwd)('remote', 'get-url', remote).returncode:
        return remote
    return None


def shared_name(cwd: Path, remote: str, default: str | None = 'main') -> str | None:
    """The shared branch: configured `[git] master_branch`, remote HEAD, main/master/trunk, then `default`."""
    return cfg(cwd).master_branch or found_name(cwd, remote, default)


def found_name(cwd: Path, remote: str, default: str | None = 'main') -> str | None:
    """F447b: the shared branch as found by itself, with no working branch set."""
    g = _git(cwd)
    r = g('symbolic-ref', '--short', f'refs/remotes/{remote}/HEAD')
    if not r.returncode and (head := r.stdout.strip()):
        return head.split('/', 1)[-1]
    for name in ('main', 'master', 'trunk'):
        if not g('rev-parse', '--verify', '-q', f'refs/heads/{name}').returncode:
            return name
    return default


def shared_branch(cwd: Path, remote: str, branch: str) -> bool:
    """Is `branch` the one everybody reads, rather than one task's own?

    It is if the remote's HEAD names it — or, seen from a worktree, if it is what the main checkout has
    out, because that is where a run merges this work whatever it is called. In the main checkout itself
    the branch you have out is just the branch you are on.
    """
    if branch == shared_name(cwd, remote):
        return True
    main = main_checkout(cwd)
    if Path(cwd).resolve() == main:
        return False
    here = _git(main)('branch', '--show-current').stdout.strip()
    return bool(here) and branch == here


def push(cwd: Path, branch: str, shared: bool = False) -> str:
    """Push `branch` to `[git] push`, merging the remote in first if it has moved. Never fatal.

    The shared branch is refused unless `shared=True` (the runner, after a tested merge). Returns one line
    to print, or '' when there is nothing to say. It merges rather than rebases when the remote has moved:
    the worktree branches are based on these commits, and rebasing what they came from turns every later
    merge into a fight. Never for the shared branch, though: that merge would be pushed untested, so the
    runner's next merge takes the remote's commits in before its gate (`runner.upstream`).
    """
    try:
        guard_main(main_checkout(cwd))  # F934: refuse slot sessions' commits in the main checkout
    except Exception:  # noqa: BLE001 - a guard never stops a push
        pass
    remote = cfg(cwd).push_remote
    if not remote:
        return ''
    g, net = _git(cwd), _net(cwd)
    if g('remote', 'get-url', remote).returncode:
        return ''
    if cfg(cwd).approve:  # F98: only an approved pitch is pushed (`push_sha`)
        return ''
    if not shared and shared_branch(cwd, remote, branch):
        return ''
    if shared and cfg(cwd).pr:  # F419: only a person's merge moves it
        return f'! {branch} is not pushed: PR mode is on'
    if not (first := net('push', '-q', remote, branch)).returncode:
        return f'pushed {branch} -> {remote}'
    why = (first.stderr.strip().splitlines() or ['no message'])[-1][:200]
    if shared:
        net('fetch', '-q', remote)
        ref = f'refs/remotes/{remote}/{branch}'
        if not g('rev-parse', '--verify', '-q', ref).returncode and \
                not g('merge-base', '--is-ancestor', ref, branch).returncode:
            # B1179: nothing to take in, so no merge ever would: say what the remote said, not "moved"
            said = [ln.removeprefix('remote:').strip() for ln in first.stderr.splitlines() if ln.startswith('remote:')]
            why = ' '.join(s for s in said if s)[:200] or why
            return (f'! {branch} did not push: {remote} refused it ({why}). {remote}/{branch} has not moved, '
                    f'so the next merge cannot fix it: push it by hand once the refusal is sorted out')
        return (f'! {branch} did not push: {remote}/{branch} has moved (or refused it). Not merged here, since '
                f'that merge would go out untested: the next merge takes it in before its gate, then pushes.')
    if g('branch', '--show-current').stdout.strip() != branch:
        return f'! {branch} did not push (it is committed locally; push it by hand)'
    if net('fetch', '-q', remote).returncode:  # the remote cannot be reached: it has not "moved"
        return f'! {branch} did not push (it is committed locally): {why}'
    if g('rev-parse', '--verify', '-q', f'refs/remotes/{remote}/{branch}').returncode:
        return f'! {branch} did not push (it is committed locally): {why}'  # refused, not moved: nothing to merge
    was = g('rev-parse', 'HEAD').stdout.strip()
    _renumber(cwd, f'refs/remotes/{remote}/{branch}', branch)
    if g('merge', '--no-edit', f'{remote}/{branch}').returncode:
        g('merge', '--abort')
        g('reset', '-q', '--keep', was)  # a renumbering goes with the merge it was for
        if branch.startswith('task/') and (out := _replace_stale(cwd, remote, branch)):
            return out
        return (f'! {branch} did not push: {remote}/{branch} has moved and merging it conflicts. '
                f'Nothing is lost — resolve it by hand, then push.')
    if net('push', '-q', remote, branch).returncode:
        return f'! {branch} did not push (it is committed locally; push it by hand)'
    return f'pushed {branch} -> {remote}, after merging {remote}/{branch} into it'


def _replace_stale(cwd: Path, remote: str, branch: str) -> str:
    """B936: origin's task/<ID> is an earlier attempt that conflicts with this one (which carried its work
    over from wip/<ID>). Keep the old copy on the remote as `<branch>-prev-<sha7>`, then replace the branch
    with --force-with-lease against the commit seen, so a push made meanwhile is never overwritten.
    '' when either step fails (the caller says the merge conflicts)."""
    g, net = _git(cwd), _net(cwd)
    old = g('rev-parse', f'refs/remotes/{remote}/{branch}').stdout.strip()
    if not old:
        return ''
    keep = f'{branch}-prev-{old[:7]}'
    if net('push', '-q', remote, f'{old}:refs/heads/{keep}').returncode:
        return ''
    if net('push', '-q', f'--force-with-lease=refs/heads/{branch}:{old}', remote, branch).returncode:
        return ''
    return f'pushed {branch} -> {remote}, replacing an earlier attempt (kept as {keep})'


def _renumber(cwd: Path, up: str, branch: str) -> None:
    """`join.renumber_upstream` for a push from `cwd`; join and state read this module, so they load here."""
    from agent_runner import join, state
    main = main_checkout(cwd)
    if state.C is None:
        state.init(cwd)
    if Path(state.ROOT).resolve() == Path(main).resolve():  # a repository the run does not work on has no plan of its
        join.renumber_upstream(cwd, up, branch.rsplit('/', 1)[-1])


def push_sha(cwd: Path, sha: str, branch: str) -> str:
    """F98: push the shared branch up to commit `sha` to `[git] push`, fast-forward only: an approved pitch. Why it
    could not, or ''."""
    remote = cfg(cwd).push_remote
    net = _net(cwd)
    if not remote:
        return 'no push remote'
    if not (r := net('push', '-q', remote, f'{sha}:refs/heads/{branch}')).returncode:
        return ''
    net('fetch', '-q', remote)
    if not _git(cwd)('merge-base', '--is-ancestor', f'refs/remotes/{remote}/{branch}', sha).returncode:
        return (r.stderr.strip().splitlines() or ['no message'])[-1][:200]
    return (f'{remote}/{branch} has moved: the next merge takes its commits in, and goes out with that merge once '
            f'it is approved')


def drop_if_merged(cwd: Path, branch: str) -> str:
    """Delete `branch` from the remote, but only once the remote's shared branch can be seen to hold it.

    Deleting it as soon as it is merged locally would take the only remote copy of work the remote's
    `main` does not have yet (when `push_merge` is off, or the push failed). What stays on the remote is
    therefore exactly "work the shared branch has not published", never a list with something missing.
    """
    remote = cfg(cwd).push_remote
    if not remote:
        return ''
    g, net = _git(cwd), _net(cwd)
    if g('remote', 'get-url', remote).returncode:
        return ''
    net('fetch', '-q', remote)
    ref = f'refs/remotes/{remote}/{branch}'
    if g('rev-parse', '--verify', '-q', ref).returncode:
        return ''
    shared = shared_name(cwd, remote)
    if g('merge-base', '--is-ancestor', ref, f'refs/remotes/{remote}/{shared}').returncode:
        return f'kept {branch} on {remote}: {remote}/{shared} does not have the merge yet'
    if net('push', '-q', remote, '--delete', branch).returncode:
        return ''
    return f'dropped {branch} from {remote}: {remote}/{shared} has the merge now'


def drop_remote(cwd: Path, branch: str) -> str:
    """Delete `branch` from `[git] push` whatever it holds: work nobody wants any more (a dropped task's
    branch, B19). Returns one line to print, or '' when the remote has no such branch or there is none."""
    remote = cfg(cwd).push_remote
    if not remote:
        return ''
    g, net = _git(cwd), _net(cwd)
    if g('remote', 'get-url', remote).returncode:
        return ''
    if not net('ls-remote', '--exit-code', '--heads', remote, branch).stdout.strip():
        return ''
    if net('push', '-q', remote, '--delete', branch).returncode:
        return f'! {branch} could not be deleted from {remote}: delete it by hand'
    g('update-ref', '-d', f'refs/remotes/{remote}/{branch}')
    return f'deleted {branch} from {remote}'


def _core_off() -> None:
    import resource
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except (ValueError, OSError):
        pass


def _no_core() -> dict:
    """T73: a project command's crash leaves no core dump (and no desktop crash toast): its exit code says it.
    Linux and macOS only; nothing on Windows."""
    return {} if os.name == 'nt' else {'preexec_fn': _core_off}


def shell(cmd: str, cwd, env: dict | None, timeout: float) -> tuple[int | None, str]:
    """Run a project's command in a shell at `cwd` for at most `timeout` seconds: (its exit code, stdout and
    stderr), or (None, '') when it ran past and was stopped. The core of state.hook and done.gate (C16); each
    says in its own way that one ran past."""
    from agent_runner import pause_hold, reaper
    a = reaper.shell_args(cmd)
    try:  # B1368: under the reaper, which a time-out or stop asks to end what it started
        r = freeze.run(a['args'], shell=a['shell'], cwd=str(cwd), capture_output=True, text=True, errors='replace',
                       env=env, timeout=timeout, communicate=reaper.stopping(pause_hold.communicate), **_no_core())
    except subprocess.TimeoutExpired:
        return None, ''
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def sync_submodules(cwd: Path) -> str:
    """B1206: put every submodule of the worktree `cwd` on the commit its HEAD records (`git submodule update
    --init --force --recursive`), so a gate or repair run after a merge that bumps a submodule builds the new
    one, not what the worktree had checked out before. '' when done or there are none, else git's error."""
    if not (Path(cwd) / '.gitmodules').exists():
        return ''
    r = git('-c', 'protocol.file.allow=always', 'submodule', 'update', '--init', '--force', '--recursive',
            cwd=cwd, stdin=subprocess.DEVNULL, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=NET_TIMEOUT)
    return '' if not r.returncode else (r.stderr.strip() or r.stdout.strip() or f'exit {r.returncode}')


GUARD_MARK = '# agent-runner F934: main checkout guard'
GUARD_HOOK = f'''#!/bin/sh
{GUARD_MARK}
# A slot session (AGENT_RUNNER_SLOT set) commits in its own worktree, never in the main checkout:
# R238/R255 found task drafts staged there by sessions that worked from the main checkout's paths.
[ -n "$AGENT_RUNNER_SLOT" ] || exit 0
[ -n "$AGENT_RUNNER_MAIN_OK" ] && exit 0
top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
[ "$top" = "%s" ] || exit 0
echo "agent-runner: a slot session may not commit in the main checkout ($top); cd to your task worktree" >&2
echo "agent-runner: and unstage what you added here (git restore --staged <file>)" >&2
exit 1
'''


def guard_main(repo: Path) -> str:
    """F934 (R238): install a pre-commit hook that refuses a commit made in the main checkout `repo` by a slot
    session. Hooks are shared by every worktree, so the hook checks the top-level folder itself. Never replaces
    a hook that is not ours, nor acts when `core.hooksPath` is set. Returns what it did, '' when nothing."""
    g = _git(repo)
    if g('config', 'core.hooksPath').stdout.strip():
        return ''
    r = g('rev-parse', '--path-format=absolute', '--git-common-dir')
    if r.returncode:
        return ''
    hook = Path(r.stdout.strip()) / 'hooks' / 'pre-commit'
    top = str(Path(repo).resolve())
    want = GUARD_HOOK % top.replace('"', '\\"')
    try:
        have = hook.read_text(encoding='utf-8') if hook.exists() else None
        if have == want or (have is not None and GUARD_MARK not in have):
            return ''
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text(want, encoding='utf-8')
        hook.chmod(0o755)
    except OSError:
        return ''
    return f'installed the main checkout guard hook at {hook}'
