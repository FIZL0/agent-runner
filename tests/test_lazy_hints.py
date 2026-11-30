#!/usr/bin/env python3
"""B938: in lazyrunner every button a single key presses shows that key in brackets before its label, and the
standard layout shows none (every hint rule is under :root.lazy).

    python3 tests/test_lazy_hints.py        (no network; under a second)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent_runner.ui_model import RUN_CONTROLS as CONTROLS  # noqa: E402

PAGE = ROOT / 'agent_runner' / 'page'
CSS = re.sub(r'/\*.*?\*/', '', (PAGE / '189-lazy.css').read_text(encoding='utf-8'), flags=re.S)
RUN_JS = (PAGE / '189-lazyrun.js').read_text(encoding='utf-8')
LAZY_JS = (PAGE / '189-lazy.js').read_text(encoding='utf-8')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


rules = re.findall(r"([^{}]*)\{content:'\[([^\]]+)\]'", CSS)
hints = {sel.strip(): key for sel, key in rules}
keys = re.search(r"LAZY_RUN_KEYS=\[([^\]]*)\]", RUN_JS).group(1)
by_tui = {c['tui']: c['key'] for c in CONTROLS if c.get('where') == 'run'}
for k in re.findall(r"'(.)'", keys):
    ctl = by_tui[k]
    sel = [s for s, h in hints.items() if f'[data-ctl="{ctl}"]' in s]
    check(any(hints[s] == k for s in sel), f'B938: the Run card button {ctl} shows [{k}] in lazy mode')
    check(all('.worksecs' in s for s in sel), f'B938: [{k}] shows only on the Work page, where the key works')
check('release_wait' in LAZY_JS and any('release_wait' in s and h == 'R' for s, h in hints.items()),
      'B938: the Release button shows [R]')
check(any('[data-new]' in s and h == 'c' for s, h in hints.items()), 'B938: New chat shows [c]')
check(any('data-about="new"' in s and h == 'n' for s, h in hints.items()), 'B938: Add a task shows [n]')
for s in hints:
    if '::before' in s and ('data-ctl' in s or 'data-new' in s or 'data-about' in s or 'aria-pressed' in s):
        check(s.startswith(':root.lazy '), f'B938: no hint outside lazy mode ({s[:60]})')
if fails:
    sys.exit(f'{len(fails)} failed')
