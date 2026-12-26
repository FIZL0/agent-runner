#!/usr/bin/env python3
"""F724: `done --blocked --device X --step Y` writes the ask file's where and steps, which Needs you shows.

    python3 tests/test_need_detail_flags.py        (no network; a few seconds, mostly git)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from _check import eq, report, run
from test_done_asks import make

from agent_runner import need_detail as N
from agent_runner import state as S

WHY = 'CONFIRM: Open the list on the phone and check the rows fit; tried the simulator: it cannot show the real fit'


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        root, env = make(Path(t).resolve())
        f = root / '.runner' / 'asks' / 'F1.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({'summary': 'Check the rows'}), encoding='utf-8')
        r = run(root, 'done', 'F1', 'F1: x', '--blocked', WHY, '--device', 'iPhone 15 Pro',
                '--step', 'Open the list', '--step', 'Scroll down', env=env)
        eq(r.returncode, 0, f'blocked with the flags: {r.stderr[-300:]}')
        d = json.loads(f.read_text(encoding='utf-8'))
        eq(d.get('summary'), 'Check the rows', 'the ask file keeps what it held')
        S.init(root)
        got = N.detail('CONFIRM', 'F1', WHY[len('CONFIRM: '):], 'job F1', '')
        eq(got['where'], 'iPhone 15 Pro', 'Needs you shows the device')
        eq(got['steps'], ['Open the list', 'Scroll down'], 'Needs you shows the steps')
        r = run(root, 'done', 'F2', 'F2: x', '--device', 'iPhone', env=env)
        eq(r.returncode, 2, '--device without --blocked is refused')
        eq((root / '.runner' / 'asks' / 'F2.json').exists(), False, 'and writes no ask file')
    return report([])


if __name__ == '__main__':
    raise SystemExit(main())
