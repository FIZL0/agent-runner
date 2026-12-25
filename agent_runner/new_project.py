"""F844: New project: a chat with Claude plans a brand new project from scratch, with no name at the start; once
the plan is laid out, Claude offers a few names, the person picks one, and `agent-runner new-project NAME --task
...` makes it: the folder, its git repository, runner.toml, a README with the plan, the agreed tasks queued in its
plan, and Runner Home lists it."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')
KINDS = 'BFTDRCK'
TASK = re.compile(r'\s*([A-Za-z])\s*:\s*(.+?)\s*(?:\|\s*files:\s*(\S.*))?\s*$')

CHAT_TEXT = (  # the first message of a New project chat (ui_model_chat.QUICK_ASKS 'newproject')
    "I want to plan a brand new project from scratch with you. It has no name yet: do not ask me for one. "
    "Ask me what I want to make, one or two questions at a time, and lay out the plan with me: what it does, "
    "the stack, and the first tasks (each one kind letter, F feature, B bug, T tests and tooling, D docs, "
    "R research, C cleanup, K concept, and one line of text). Once I say the plan is right, offer me 3 to 5 "
    "short name options (letters, digits, - or _) and let me pick one. Then make the project with "
    "`agent-runner new-project <name> --summary \"<one line>\" --task \"F: <text>\" --task ...` "
    "(add `| files: a,b` to a task when its files are known; `--in <folder>` only if I name a place), "
    "and tell me where it is and what it queued. Build nothing yourself.")


def default_parent() -> Path:
    """Where a new project's folder goes: beside this project's main checkout (the parent of its shared git dir's
    folder, so a slot worktree gives the same place), else the current folder."""
    try:
        r = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return Path(r.stdout.strip()).resolve().parent.parent
    except OSError:
        pass
    return Path.cwd()


def parse_task(text: str) -> tuple[str, str, str]:
    """'F: text | files: a,b' -> ('F', 'text', 'a,b'); raises ValueError when it is not that shape."""
    m = TASK.fullmatch(text or '')
    if not m or m.group(1).upper() not in KINDS:
        raise ValueError(f'a task is "KIND: text" with KIND one of {", ".join(KINDS)}, not {text!r}')
    return m.group(1).upper(), m.group(2), (m.group(3) or '').strip()


SLOT_VARS = ('AGENT_RUNNER', 'AGENT_RUNNER_SLOT', 'AGENT_RUNNER_WORKTREE', 'AGENT_RUNNER_MARKER')


def clean_env() -> dict:
    """The environment for `plan add` in the new project: without a slot's variables, which would tie the
    command to the project that slot works on."""
    return {k: v for k, v in os.environ.items() if k not in SLOT_VARS}


def _git(root: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(['git', *a], cwd=str(root), capture_output=True, text=True)


def readme(name: str, summary: str, tasks: list[tuple[str, str, str]]) -> str:
    lines = [f'# {name}', '']
    if summary:
        lines += [summary, '']
    if tasks:
        lines += ['## Plan', '', *[f'- {k}: {t}' for k, t, _ in tasks], '']
    return '\n'.join(lines)


def make(name: str, tasks: list[str], summary: str = '', parent: Path | None = None,
         runner: list[str] | None = None, home: bool = True) -> dict:
    """Make project `name` in `parent`: {'ok', 'out', 'root', 'queued': [ids]}. Refuses a bad name, a bad task or
    a folder that already exists, before it writes anything."""
    if not NAME.fullmatch(name or ''):
        return {'ok': False, 'out': f'{name!r} is not a project name: letters, digits, ., - or _ (at most 64)',
                'root': '', 'queued': []}
    try:
        parsed = [parse_task(t) for t in tasks]
    except ValueError as e:
        return {'ok': False, 'out': str(e), 'root': '', 'queued': []}
    root = (parent or default_parent()).expanduser().resolve() / name
    if root.exists():
        return {'ok': False, 'out': f'{root} is there already: pick another name', 'root': str(root), 'queued': []}
    from agent_runner import setup
    root.mkdir(parents=True)
    (root / 'README.md').write_text(readme(name, summary, parsed), encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    setup.write_toml(root)
    for cmd in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-qm', f'Start {name}: {summary or "a new project"}']):
        r = _git(root, *cmd)
        if r.returncode:
            return {'ok': False, 'out': f'git {cmd[0]} failed in {root}: {(r.stderr or r.stdout).strip()}',
                    'root': str(root), 'queued': []}
    if runner is None:
        from agent_runner.config import runner_cmd
        runner = runner_cmd()
    queued = []
    for kind, text, files in parsed:  # --force: the agreed tasks of a fresh plan, never "the same work" as each other
        r = subprocess.run([*runner, 'plan', 'add', kind, text, *(['--files', files] if files else []), '--force'],
                           cwd=str(root), capture_output=True, text=True, env=clean_env())
        m = re.search(r'\badded (\w+)', r.stdout)
        if r.returncode or not m:
            return {'ok': False, 'out': f'{root} was made, but the task {kind}: {text} was not queued (queue it '
                                        f'there with plan add): {(r.stderr or r.stdout).strip()}',
                    'root': str(root), 'queued': queued}
        queued.append(m.group(1))
    listed = ''
    if home:
        from agent_runner import home as H
        _, listed = H.add_project(str(root))
    out = f'made {name} at {root}' + (f', queued {", ".join(queued)}' if queued else ', no tasks queued')
    return {'ok': True, 'out': out + (f'; {listed}' if listed else ''), 'root': str(root), 'queued': queued}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog='agent-runner new-project',
                                 description='Make a new project: folder, git repo, runner.toml, its plan with the '
                                             'given tasks; Runner Home lists it.')
    ap.add_argument('name')
    ap.add_argument('--task', action='append', default=[], help='"KIND: text" or "KIND: text | files: a,b"; repeat')
    ap.add_argument('--summary', default='', help='one line: what the project is')
    ap.add_argument('--in', dest='parent', default='', help='the folder to make it in (default: beside this repo)')
    a = ap.parse_args(argv)
    r = make(a.name, a.task, a.summary, Path(a.parent) if a.parent else None)
    print(r['out'], file=sys.stdout if r['ok'] else sys.stderr)
    return 0 if r['ok'] else 1
