#!/usr/bin/env python3
"""F643: `run shot` takes a headless screenshot and finds sideways overflow.

    python3 tests/test_shot.py     (skips the browser part when no chromium is installed)
"""
from __future__ import annotations

import contextlib
import io
import tempfile
from pathlib import Path

from _check import check, report

from agent_runner import shot

WIDE = '<html><head></head><body style="margin:0"><div id="wide" style="width:900px;height:20px"></div></body></html>'
FITS = ('<html><head><meta name="viewport" content="width=device-width"></head>'
        '<body style="margin:0"><p>fits</p></body></html>')


def test_parts() -> None:
    h = shot.probe_html(WIDE, 'file:///x/page.html')
    check('<base href="file:///x/page.html">' in h and shot.MARK in h, 'probe adds base and script', h)
    check(shot.parse(f'<html {shot.MARK}="900|390|div#wide 900px">') == (900, 390, ['div#wide 900px']), 'parse')
    check(shot.parse('<html>') is None, 'parse: no mark')
    check(shot.url_of('http://a/b') == 'http://a/b' and shot.url_of('x.html').startswith('file:///'), 'url_of')
    check('--force-dark-mode' in shot.flags(390, 900, True), 'dark flag')
    check(shot.cmd_shot([]) == 2, 'no page: usage')


def run_shot(args: list[str]) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = shot.cmd_shot(args)
    return code, out.getvalue()


def test_browser() -> None:
    if not shot.browser():
        print('no chromium here: browser part skipped')
        return
    with tempfile.TemporaryDirectory() as t:
        wide, fits = Path(t) / 'wide.html', Path(t) / 'fits.html'
        wide.write_text(WIDE, encoding='utf-8')
        fits.write_text(FITS, encoding='utf-8')
        png = Path(t) / 'w.png'
        code, said = run_shot([str(wide), '--width', '390', '--out', str(png)])
        check(code == 1 and 'overflow: page' in said and 'div#wide' in said, 'too wide page: overflow found', said)
        check(png.exists() and png.stat().st_size > 0, 'screenshot written', said)
        code, said = run_shot([str(fits), '--width', '390', '--dark', '--out', str(Path(t) / 'f.png')])
        check(code == 0 and 'overflow: none' in said, 'fitting page: no overflow', said)


if __name__ == '__main__':
    raise SystemExit(report([test_parts, test_browser]))
