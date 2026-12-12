#!/usr/bin/env python3
"""F782: an edit outside the repo is recorded in the setup doc; `done --outside-repo` refuses while it is not."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

from _check import check, eq, has, report

from agent_runner import outside_repo as O


def git(cwd: Path, *args: str) -> None:
    subprocess.run(['git', *args], cwd=str(cwd), check=True, capture_output=True)


def main() -> None:
    eq(O.setup_doc(NS(raw={'plan': {}})), 'docs/SETUP.md', 'default doc')
    eq(O.setup_doc(NS(raw={'plan': {'setup_doc': 'SETUP.md'}})), 'SETUP.md', 'own doc')
    has(O.brief_rule(NS(raw={'plan': {'setup_doc': 'X.md'}})), '`X.md`', 'brief names the doc')
    has(O.brief_rule(NS(raw={'plan': {}})), '--outside-repo', 'brief names the flag')

    eq(O.personal_details('edit ~/.config/hypr/rules.conf: workspace <N>'), [], 'a general recipe passes')
    check(O.personal_details('/home/alice/.config/x'), 'a home path is found')
    check(O.personal_details('connect to 192.168.1.4'), 'an IP is found')
    check(O.personal_details('127.0.0.1 and 10.0.0.9'), 'a loopback hides no other IP')
    check(O.personal_details('monitor on bigbox', host='bigbox'), 'the hostname is found')

    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        git(r, 'init', '-q', '-b', 'main')
        git(r, 'config', 'user.email', 'a@b')
        git(r, 'config', 'user.name', 'a')
        (r / 'docs').mkdir()
        (r / 'docs/SETUP.md').write_text('# Setup\n')
        git(r, 'add', '-A')
        git(r, 'commit', '-qm', 'base')
        git(r, 'checkout', '-qb', 'task/F1')
        eq(O.refusal(None, r, 'docs/SETUP.md', 'main'), None, 'no flag, no check')
        has(O.refusal('', r, 'docs/SETUP.md', 'main') or '', 'needs what', 'empty flag refused')
        has(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main') or '', 'unchanged', 'unchanged doc refused')
        (r / 'docs/SETUP.md').write_text('# Setup\n\nHyprland: ~/.config/hypr/ rule for workspace <N>.\n')
        eq(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main'), None, 'uncommitted change passes')
        git(r, 'commit', '-qam', 'doc')
        eq(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main'), None, 'committed change passes')
        (r / 'docs/SETUP.md').write_text('# Setup\n\nsee /home/alice/.config/hypr\n')
        has(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main') or '', 'home path', 'personal detail refused')
        git(r, 'commit', '-qam', 'detail in')
        (r / 'docs/SETUP.md').write_text('# Setup\n\nHyprland: ~/.config/hypr/ rule for workspace <N>.\n')
        git(r, 'commit', '-qam', 'detail out')
        eq(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main'), None, 'a detail added then removed is not counted')
        (r / 'docs/SETUP.md').write_text('# Setup\n')
        has(O.refusal('hypr rules', r, 'docs/SETUP.md', 'main') or '', 'unchanged', 'a doc only cut back is unchanged')


if __name__ == '__main__':
    raise SystemExit(report([main]))
