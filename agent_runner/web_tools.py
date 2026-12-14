"""F725: the Tools page's Machines: this machine's name and, for each SSH device, the ssh host that reaches it
(e.g. ryha as omarchy-desktop), so a control session asked about a project on another machine knows where to look."""
from __future__ import annotations

import socket


def here() -> str:
    """This machine's name, short (no domain)."""
    try:
        return socket.gethostname().split('.')[0]
    except OSError:
        return ''


def ssh_host(dev: dict) -> str:
    """What to give `ssh` to reach an SSH device: its ~/.ssh/config alias, else user@host (with ' -p PORT' when not 22)."""
    if dev.get('kind') != 'ssh':
        return ''
    if dev.get('alias'):
        return dev['alias']
    host = dev.get('host') or ''
    if not host:
        return ''
    port = str(dev.get('port') or 22)
    return f"{dev['user'] + '@' if dev.get('user') else ''}{host}" + ('' if port == '22' else f' -p {port}')


def machines(tools: list[dict]) -> list[dict]:
    """This machine first, then each SSH device: {name, ssh, here}."""
    out = [{'name': here() or 'this machine', 'ssh': '', 'here': True}]
    for t in tools:
        if t.get('source') == 'device' and t.get('kind') == 'ssh':
            h = ssh_host(t)
            if h:
                out.append({'name': t.get('label') or t.get('name', ''), 'ssh': h, 'here': False})
    return out


def line(ms: list[dict]) -> str:
    """One line for a brief or a status: 'Machines: ryha (this machine); box as ssh omarchy-desktop'."""
    parts = [f"{m['name']} (this machine)" if m['here'] else f"{m['name']} as ssh {m['ssh']}" for m in ms]
    return 'Machines: ' + '; '.join(parts)


# --- F771: the Tools page's Launch: a copyable command per way to start agent-runner -------------------------------

def _worktrees(root) -> list[tuple[str, str]]:
    """(path, branch) of each git worktree of `root`'s repo, the main checkout first; [] when git cannot say."""
    import subprocess
    try:
        out = subprocess.run(['git', '-C', str(root), 'worktree', 'list', '--porcelain'], capture_output=True,
                             text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    got, path = [], ''
    for ln in out.splitlines():
        if ln.startswith('worktree '):
            path = ln[9:]
            got.append((path, ''))
        elif ln.startswith('branch ') and got:
            got[-1] = (path, ln[7:].removeprefix('refs/heads/'))
    return got


def launches(root=None, trees: list[tuple[str, str]] | None = None, most: int = 8) -> list[dict]:
    """[{'label', 'cmd'}]: the installed (released) version, it upgraded first, the main checkout's ./run, and each
    task branch's worktree build (task/* or wip/*, at most `most`). Each command runs in the project's folder."""
    import shlex
    from pathlib import Path
    root = Path(root) if root else Path(__file__).resolve().parent.parent
    out = [{'label': 'Released version (installed)', 'cmd': 'agent-runner'},
           {'label': 'Newest release (upgrade, then start)', 'cmd': 'uv tool upgrade agent-runner && agent-runner'}]
    trees = _worktrees(root) if trees is None else trees
    if (root / 'run').exists() or trees:
        main = trees[0][0] if trees else str(root)
        out.append({'label': 'Main checkout (newest landed work)', 'cmd': shlex.quote(main + '/run')})
    n = 0
    for path, br in trees[1:]:
        if br.startswith(('task/', 'wip/')) and n < most:
            n += 1
            out.append({'label': f'Work in progress: {br}', 'cmd': shlex.quote(path + '/run')})
    return out
