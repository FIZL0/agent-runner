"""F532: setup's first-run questions: answers land in the right file, Enter keeps defaults, no terminal asks nothing."""
from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import tomllib
from pathlib import Path

from _check import check, eq, report

from agent_runner import setup as S


def repo() -> Path:
    d = Path(tempfile.mkdtemp())
    subprocess.run(['git', 'init', '-q', str(d)], check=True)
    return d


def load(f: Path) -> dict:
    return tomllib.loads(f.read_text(encoding='utf-8')).get('run', {})


def run(root: Path, answers: list[str] | None, tty: bool = True) -> tuple[list[str], list[str]]:
    asked: list[str] = []
    it = iter(answers or [])

    def read(q):
        asked.append(q)
        return next(it)
    with contextlib.redirect_stdout(io.StringIO()):
        said = S.offer_setup_questions(root, tty=tty, read=read)
    return said, asked


# answers land in the right file
r = repo()
said, asked = run(r, ['approve', '5', '80', '70'])
eq(len(asked), 4, 'four questions asked')
eq(load(r / 'runner.toml'), {'approve': True}, 'approve goes in runner.toml')
eq(load(r / 'runner.local.toml'), {'slots': 5, 'weekly_max': 80, 'session_max': 70}, 'slots and caps in runner.local.toml')
check(any('skill' in s for s in said), 'it says before the skill and rules pointer are installed')

# Enter keeps each default; a wrong answer is asked again
r = repo()
_, asked = run(r, ['', 'lots', '', '', ''])
eq(len(asked), 5, 'a wrong answer is asked again')
eq(load(r / 'runner.toml'), {'approve': False}, 'Enter: push on its own')
eq(load(r / 'runner.local.toml'), {'slots': 2, 'weekly_max': 90, 'session_max': 90}, 'Enter: default slots and caps')

# no terminal: nothing asked, defaults written
r = repo()
_, asked = run(r, None, tty=False)
eq(asked, [], 'no terminal asks nothing')
eq(load(r / 'runner.local.toml'), {'slots': 2, 'weekly_max': 90, 'session_max': 90}, 'no terminal writes the defaults')
eq(load(r / 'runner.toml'), {'approve': False}, 'no terminal: approve default in runner.toml')

# a key already set is not asked again
_, asked = run(r, None)
eq(asked, [], 'a second setup asks nothing already set')

raise SystemExit(report([]))
