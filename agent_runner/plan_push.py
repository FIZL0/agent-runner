"""B1235: a hand plan edit's push, after the plan lock is let go and in a process of its own.

`plan._commit` commits under the plan lock; the push goes out here, once the lock is free, so a remote that
hangs (a credential helper calling `gh auth status`, say) never holds every other plan edit and the run. The
push runs detached in its own session, its output in `<notes>/plan-push-<pid>.log`, its pid in `plan-push.pid`; the
command waits up to WAIT s for it, says what it said, and otherwise leaves it going in the background (each
network step of it ends at `gitops.NET_TIMEOUT`, its whole process group killed).

    python3 -m agent_runner.plan_push <checkout>    (what the detached process runs)
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

WAIT = 15.0  # s the plan command waits for its push before leaving it to the background


def _wait() -> float:
    try:
        return float(os.environ.get('AGENT_RUNNER_PUSH_WAIT', WAIT))
    except ValueError:
        return WAIT


def needed(root: Path) -> bool:
    """True when `plan._push` would talk to the remote (its checks before the network, done here at no cost)."""
    from agent_runner import gitops
    from agent_runner.config import cfg
    from agent_runner.gitops import git
    c = cfg(root)
    remote = c.push_remote
    if not remote or git('remote', 'get-url', remote, cwd=root).returncode:
        return False
    branch = git('branch', '--show-current', cwd=root).stdout.strip()
    return bool(branch) and branch == gitops.shared_name(root, remote) and not c.approve


def start(root: Path) -> None:
    """Push `root`'s shared branch in a detached process; print its warning, or that it goes on in the background."""
    from agent_runner.config import cfg
    if not needed(root):
        from agent_runner import plan as P
        if why := P._push(root):  # a refusal that needs no network (PR mode, merges kept local)
            print(f'! plan edit committed here but not pushed: {why}', file=sys.stderr)
        return
    notes = cfg(root).notes('plan-push.log').parent
    notes.mkdir(parents=True, exist_ok=True)
    log = notes / f'plan-push-{os.getpid()}.log'  # one a command: two pushes at once never share one
    pkg = str(Path(__file__).resolve().parent.parent)
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(filter(None, (pkg, os.environ.get('PYTHONPATH'))))}
    with open(log, 'w', encoding='utf-8') as out:
        try:
            p = subprocess.Popen([sys.executable, '-m', 'agent_runner.plan_push', str(root)], cwd=str(root),
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env,
                                 start_new_session=os.name != 'nt')
        except OSError as e:
            print(f'! plan edit committed here but not pushed: {e}', file=sys.stderr)
            return
    with open(notes / 'plan-push.pid', 'a', encoding='utf-8') as pf:  # one line a push: two at once keep both
        pf.write(f'{p.pid}\n')
    deadline = time.time() + _wait()
    while p.poll() is None and time.time() < deadline:
        time.sleep(0.1)
    if p.poll() is None:
        print(f'! plan edit committed here; its push goes on in the background (pid {p.pid}, '
              f'log {log}): the remote is slow to answer', file=sys.stderr)
        return
    if said := log.read_text(encoding='utf-8', errors='replace').strip():
        print(said, file=sys.stderr)
    log.unlink(missing_ok=True)  # said: a log is kept only for a push still going


def main(argv: list[str]) -> int:
    from agent_runner import plan as P
    if why := P._push(Path(argv[0])):
        print(f'! plan edit committed here but not pushed: {why}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
