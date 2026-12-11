#!/usr/bin/env python3
"""Tests picked by changed files, on this repo."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
from _check import check, eq, report  # noqa: E402
from agent_runner import test_map as TM  # noqa: E402

every = TM.suites(ROOT)

got, full = TM.pick(ROOT, ['agent_runner/merge_wait.py'])
check('test_release_fix_wait.py' in got, 'merge_wait picks test_release_fix_wait')
check('test_merge.py' in got, 'merge_wait picks test_merge')
check(not full and len(got) < len(every), 'merge_wait is not the full gate')

css = sorted(p.name for p in (ROOT / 'agent_runner' / 'page').glob('*.css'))
got, full = TM.pick(ROOT, ['agent_runner/page/' + css[0]])
check(bool(got) and not full, 'page CSS picks some suites')
check(all(s.startswith('test_web') for s in got), 'page CSS picks web suites only')

got, full = TM.pick(ROOT, ['tests/_check.py'])
check(full, '_check.py is the full gate')
eq(got, every, '_check.py picks everything')
for f in ['agent_runner/config.py', 'runner.toml', 'some/unknown.bin']:
    check(TM.pick(ROOT, [f])[1], f + ' is the full gate')
eq(TM.pick(ROOT, ['docs/REFERENCE.md']), ([], False), 'docs pick nothing')
eq(TM.pick(ROOT, ['tests/test_merge.py']), (['test_merge.py'], False), 'a suite picks itself')

check(TM.full_gate_due(0, 10, release=True), 'full gate before a release')
check(not TM.full_gate_due(0, 10), 'not on the 1st merge')
check(TM.full_gate_due(9, 10), 'on the 10th merge')
check(TM.full_gate_due(0, 0), 'every 0 means always')
sys.exit(report([]))
