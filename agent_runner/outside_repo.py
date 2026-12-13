"""F782: an edit a task makes outside its repo (desktop config, system files, a service) is recorded as a
general recipe in the repo's setup doc ([plan] setup_doc), and `done --outside-repo` checks that it was."""
from __future__ import annotations

import getpass
import re
import socket
import subprocess
from pathlib import Path

DEFAULT_DOC = 'docs/SETUP.md'

BRIEF_RULE = (
    'Edits outside the repo: when the task changes anything outside this repo (window-manager or desktop config, '
    'system files, a service), record it in `{doc}` in the same commit: the path in general form (`~/.config/…`), '
    'what changed (with placeholders where it depends on the machine), why, and what happens without it. No '
    'personal details there (no usernames, hostnames, IPs, monitor names, tokens or home paths): values that only '
    'apply to this machine go in a git-ignored local note (like runner.local.toml). Then give `done` '
    '`--outside-repo "<what you edited>"`; it refuses while `{doc}` is unchanged.'
)


def setup_doc(c) -> str:
    """The setup doc's path, relative to the repo ([plan] setup_doc)."""
    try:
        v = c.raw['plan'].get('setup_doc', DEFAULT_DOC)
    except (AttributeError, KeyError, TypeError):
        v = DEFAULT_DOC
    return str(v or DEFAULT_DOC)


def brief_rule(c) -> str:
    return BRIEF_RULE.format(doc=setup_doc(c))


def _git(cwd: Path, *args: str) -> str:
    r = subprocess.run(['git', *args], cwd=str(cwd), capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ''


def _base(cwd: Path, base: str | None) -> str:
    return _git(cwd, 'merge-base', 'HEAD', base).strip() if base else ''


def doc_changed(cwd: Path, doc: str, base: str | None) -> bool:
    """True when the branch (since its base) or the working tree changes `doc`."""
    if _git(cwd, 'status', '--porcelain', '--', doc).strip():
        return True
    mb = _base(cwd, base)
    return bool(mb and _git(cwd, 'diff', '--name-only', f'{mb}..HEAD', '--', doc).strip())


def personal_details(text: str, user: str | None = None, host: str | None = None) -> list[str]:
    """What in `text` (the added lines) looks like this machine's own details."""
    found = []
    if re.search(r'/(home|Users)/[A-Za-z0-9_.-]+', text):
        found.append('a home path (write ~/… instead)')
    if any(ip not in ('127.0.0.1', '0.0.0.0') for ip in re.findall(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', text)):
        found.append('an IP address')
    if re.search(r'\b(?:e?DP|HDMI-[A-Z]|DVI-[A-Z]|VGA)-\d+\b', text):
        found.append('a monitor name (write <monitor> instead)')
    if re.search(r'\b(?:gh[pousr]_|github_pat_|sk-|xox[bpa]-)[A-Za-z0-9_-]{8,}|\b[A-Fa-f0-9]{32,}\b', text):
        found.append('what looks like a token')
    for name, what in ((user, 'your username'), (host, 'this hostname')):
        if name and len(name) > 2 and re.search(rf'\b{re.escape(name)}\b', text):
            found.append(what)
    return found


def added_lines(cwd: Path, doc: str, base: str | None) -> str:
    out = _git(cwd, 'diff', '--', doc) + _git(cwd, 'diff', '--cached', '--', doc)
    if mb := _base(cwd, base):
        out += _git(cwd, 'diff', f'{mb}..HEAD', '--', doc)
    return '\n'.join(ln[1:] for ln in out.splitlines() if ln.startswith('+') and not ln.startswith('+++'))


def refusal(what: str | None, cwd: Path, doc: str, base: str | None, prog: str = 'done') -> str | None:
    """Why `done --outside-repo WHAT` refuses, or None."""
    if what is None:
        return None
    if not what.strip():
        return f'{prog}: --outside-repo needs what you edited outside the repo. Nothing ticked.'
    if not doc_changed(cwd, doc, base):
        return (f'{prog}: this task edited outside the repo ({what}), but {doc} is unchanged: add a general recipe '
                f'there (the path as ~/…, what changed with placeholders, why, what happens without it). '
                f'Nothing ticked.')
    try:
        user, host = getpass.getuser(), socket.gethostname()
    except Exception:
        user = host = None
    if bad := personal_details(added_lines(cwd, doc, base), user, host):
        return (f'{prog}: {doc} gains personal details ({", ".join(bad)}): keep machine-only values in a '
                f'git-ignored local note (like runner.local.toml). Nothing ticked.')
    return None
