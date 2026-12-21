#!/usr/bin/env python3
"""B1194: an R/K task that asks for a page with pick buttons is not ticked on pictures alone, and the Ready card of a
task that added pictures shows them.

    python3 tests/test_page_asked.py        (no agent, no network)
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

from _check import eq, report
from _ui_model import fake_run, in_tmp
from agent_runner import need_detail as N
from agent_runner import page_asked as PA
from agent_runner import state as S

R52 = 'Design 3 app icons and publish a concept page with pick buttons so the person can pick one.'
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8"/></svg>\n'


def git(repo: Path, *a: str) -> str:
    return subprocess.run(['git', *a], cwd=repo, capture_output=True, text=True, check=True).stdout


def test_not_ticked(tmp: Path) -> None:
    """An R task that asks for a concept page and lands only SVGs is refused; with a page it ticks."""
    fake_run(tmp)
    a = SimpleNamespace(id='R52', blocked=None, artifact=None, ready_link='')
    eq(bool(PA.refusal(a, S.C, R52)), True, 'R52 with SVGs and no page: done refuses to tick it')
    eq(PA.refusal(SimpleNamespace(id='R52', blocked=None, artifact='https://claude.ai/x', ready_link=''), S.C, R52),
       None, 'with its page given, it ticks')
    eq(PA.refusal(SimpleNamespace(id='B52', blocked=None, artifact=None, ready_link=''), S.C, R52), None,
       'a bug task is not held to it')
    eq(PA.refusal(a, S.C, 'Measure the merge time'), None, 'an R task that asks for no page ticks')
    eq(PA.refusal(SimpleNamespace(id='R52', blocked='DECIDE: x', artifact=None, ready_link=''), S.C, R52), None,
       'blocking is never refused by it')


def test_card_shows_pictures(tmp: Path) -> None:
    """The ready card of a task that added SVG and PNG pictures shows them."""
    repo = fake_run(tmp)
    git(repo, 'branch', '-M', 'main')
    git(repo, 'checkout', '-qb', 'task/R52')
    (repo / 'docs' / 'img' / 'icon').mkdir(parents=True)
    (repo / 'docs' / 'img' / 'icon' / 'a.svg').write_text(SVG)
    (repo / 'docs' / 'img' / 'icon' / 'b.png').write_bytes(b'\x89PNG\r\n\x1a\n' + bytes(40))
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'icons')
    eq(PA.added_pictures(repo), ['docs/img/icon/a.svg', 'docs/img/icon/b.png'], 'the pictures the branch added')
    eq(len(PA.ready_shots(S.C, 'R52', repo)), 2, 'both are kept for the ready item')
    d = N.detail('READY', 'ready-R52', 'Icons are ready: pick one', 'Icons', '')
    eq([s['caption'] for s in d['shots']], ['docs/img/icon/a.svg', 'docs/img/icon/b.png'], 'the card shows both')
    eq(PA.ready_shots(S.C, 'R52', repo), [], 'an ask file already there is kept as written')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(t) for t in (test_not_ticked, test_card_shows_pictures)]))
