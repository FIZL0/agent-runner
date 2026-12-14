#!/usr/bin/env python3
"""F704c: dark-mode screenshots of the lab's example run at phone, tablet and wide widths.

    python3 tests/test_lab_shots.py   (skips when no chromium is installed)

Writes build/lab-shots/<width>.png; the shot from the run before is kept as
<width>-before.png, so a change that breaks the layout shows a before/after.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT))

from _check import check, report  # noqa: E402

from agent_runner import shot  # noqa: E402
import lab  # noqa: E402

OUT = ROOT / 'build' / 'lab-shots'
WIDTHS = {'phone': 390, 'tablet': 820, 'wide': 1280}


def main() -> int:
    if not shot.browser():
        print('no chromium here: lab shots skipped')
        return report([])
    OUT.mkdir(parents=True, exist_ok=True)
    srv, _state = lab.serve(port=0)
    try:
        url = f'http://127.0.0.1:{srv.server_address[1]}/?t={lab.TOKEN}'
        for name, width in WIDTHS.items():
            png = OUT / f'{name}.png'
            if png.exists():
                os.replace(png, OUT / f'{name}-before.png')
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                code = shot.cmd_shot([url, '--width', str(width), '--dark', '--out', str(png)])
            text = said.getvalue()
            # the lab server's own request errors land here too; show only the shot's lines
            for line in text.splitlines():
                if line.startswith(('screenshot:', 'overflow:')):
                    print(f'{name}: {line}')
            check(code in (0, 1) and png.exists() and png.stat().st_size > 0, f'{name} screenshot written', text)
    finally:
        srv.stop()
    return report([])


if __name__ == '__main__':
    sys.exit(main())
