#!/usr/bin/env python3
"""B903: a Tools page terminal (tool-ID) opened in the run page attaches to its ttyd, not 'is not a session', and the
no-terminal view carries the terminal's look."""
from __future__ import annotations

import subprocess
import sys

from _check import check, eq, report

from agent_runner import tools_terminal as TT, web as W


def test_tool_frame() -> None:
    terms = W.Terminals('tok', 8123, '127.0.0.1')
    proc = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
    try:
        TT._terms['abc'] = TT.TtydTerm(proc, 9999, 'home')
        got = terms.open('tool-abc')
        check(got['ok'], f'a live tool terminal attaches: {got}')
        eq(got.get('path'), '/t/tok/tool-abc/', 'it is served under its own path')
        check(got.get('look') in ('dark', 'light'), 'it has the terminal look')
        gone = terms.open('tool-nope')
        check(not gone['ok'] and 'is not a session' not in gone['out'], f'an ended one says so: {gone}')
        check(gone.get('look') in ('dark', 'light'), 'the none view has the terminal look')
        check(W.no_session('xyz').get('look') in ('dark', 'light'), 'no_session has the terminal look')
    finally:
        TT._terms.pop('abc', None)
        proc.kill()
        proc.wait()


if __name__ == '__main__':
    sys.exit(report([test_tool_frame]))
