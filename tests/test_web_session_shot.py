#!/usr/bin/env python3
"""T218: the session shot harness (_session_shot) drives a scripted agent session through a real ttyd into the run page
in headless Chromium, at 390 and 1280, and measures where its end stands against the dock's chips.

    python3 tests/test_web_session_shot.py      (needs ttyd and Chromium; about 20 s)
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

from _check import check, eq, report

import _session_shot as SS


def test_script() -> None:
    s = SS.session_script(['a b', SS.RULE, "it's"])
    check(s.startswith('stty -echo'), 'the session echoes nothing the frame types')
    check('"$rule"' in s and "'it'\"'\"'s'" in s, 'a rule is as wide as the terminal, words are quoted', s)
    check(s.rstrip().endswith('exec sleep 600'), 'the session waits after its screen')


def test_shots() -> None:
    # SESSION_SHOT_DIR=<folder> keeps the pictures there to look at; else they go with a temporary folder
    keep = os.environ.get('SESSION_SHOT_DIR')
    tmp = Path(keep) if keep else Path(tempfile.mkdtemp(prefix='t218-'))
    try:
        for width in (390, 1280):
            got = SS.shoot(width, SS.claude_end(), tmp / f'end-{width}.png')
            if 'skip' in got:
                print(f'  skip: {got["skip"]}')
                return
            check('error' not in got, f'at {width} the probe ran', got.get('error'))
            eq((got.get('up'), got.get('drawn'), got.get('winW')), (True, True, width), f'at {width} the session is connected and drawn')
            done = [r for r in got.get('rows') or [] if 'Sautéed' in r[0]]
            check(done, f'at {width} the session\'s end line is drawn', got.get('rows'))
            check(got.get('chipsTop') is not None, f'at {width} the dock has its chips row', got)
            if done and got.get('chipsTop') is not None:
                # the end line, not the agent CLI's prompt and footer under it: the page puts those under the dock on purpose
                check(done[-1][2] <= got['chipsTop'] + 1, f'at {width} the end line stands above the chips (B1244)', (done, got['chipsTop']))
            check(got.get('shot') and Path(got['shot']).stat().st_size > 1000, f'at {width} a screenshot was taken')
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def test_real_claude() -> None:
    # T237: a real Claude Code session through the harness; it spends a Claude turn, so only with SESSION_SHOT_CLAUDE=1
    cmd = SS.claude_cmd()
    if os.environ.get('SESSION_SHOT_CLAUDE') != '1' or not cmd:
        print('  skip: set SESSION_SHOT_CLAUDE=1 (and have claude) for the real session')
        return
    keep = os.environ.get('SESSION_SHOT_DIR')
    tmp = Path(keep) if keep else Path(tempfile.mkdtemp(prefix='t237-'))
    try:
        for width in (390, 1280):
            got = SS.shoot(width, [], tmp / f'claude-{width}.png', wait_ms=15000, cmd=SS.claude_cmd(), settle_ms=30000)
            if 'skip' in got:
                print(f'  skip: {got["skip"]}')
                return
            eq((got.get('up'), got.get('drawn')), (True, True), f'at {width} the real session is connected and drawn')
            done = [r for r in got.get('rows') or [] if ' · done' in r[0] or r[0].startswith('● ready')]
            check(done, f'at {width} the real session answered', got.get('rows'))
            if done and got.get('chipsTop') is not None:
                check(done[-1][2] <= got['chipsTop'] + 1, f'at {width} the real end line stands above the chips', (done, got['chipsTop']))
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(report([test_script, test_shots, test_real_claude]))
