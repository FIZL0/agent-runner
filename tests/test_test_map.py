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

# B1295: another project (no agent_runner/): Rust integration tests are placed, everything else is whole
import tempfile  # noqa: E402
rs = Path(tempfile.mkdtemp())
(rs / 'tests').mkdir()
(rs / 'src').mkdir()
(rs / 'Cargo.toml').write_text('[workspace]\nmembers = ["core"]\n[package]\nname = "app"\n')
(rs / 'core' / 'tests').mkdir(parents=True)
(rs / 'core' / 'Cargo.toml').write_text('[package]\nname = "app-core"\nversion = "0.1.0"\n')
for f in ('tests/a.rs', 'tests/b.rs', 'core/tests/c.rs', 'src/lib.rs', 'tests/test_x.py'):
    (rs / f).write_text('\n')
eq(TM.pick(rs, ['tests/a.rs', 'tests/b.rs']), (['cargo:app:a', 'cargo:app:b'], False), 'Rust test-only change')
eq(TM.pick(rs, ['core/tests/c.rs']), (['cargo:app-core:c'], False), 'a member crate test')
for ch in (['src/lib.rs'], ['tests/a.rs', 'core/tests/c.rs'], ['tests/common/mod.rs'], ['Cargo.lock'],
           ['tests/gone.rs'], ['tests/test_x.py'], ['some/unknown.bin']):
    check(TM.pick(rs, ch)[1], f'{ch} is the full gate')
eq(TM.pick(rs, ['README.md', 'docs/x.md']), ([], False), 'docs pick nothing in another project')
eq(TM.cargo_narrow('cargo fmt --check && cargo clippy -- -D warnings && cargo test', ['cargo:app:a', 'cargo:app:b']),
   'cargo fmt --check && cargo clippy -- -D warnings && cargo test -p app --test a --test b',
   'only `cargo test` is narrowed; fmt and clippy stay')
for t in ('cargo test --workspace', 'make check', 'cargo test && cargo test'):
    eq(TM.cargo_narrow(t, ['cargo:app:a']), None, f'{t!r} is not narrowed')
sys.exit(report([]))
