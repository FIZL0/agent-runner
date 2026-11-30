#!/usr/bin/env python3
"""B930: write_whole's replace tries again while another process holds the file (Windows).

    python3 tests/test_whole_write.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from _check import check, eq, report

from agent_runner import whole_write as W  # noqa: E402


def test_retry():
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a', Path(d) / 'b'
        a.write_text('new')
        n = []

        def flaky(s, t):
            n.append(1)
            if len(n) <= 2:
                raise PermissionError(13, 'Access is denied')
            os.replace(s, t)
        W.replace_retrying(a, b, retry=True, replace=flaky)
        eq(len(n), 3, 'failed twice, then replaced')
        eq(b.read_text(), 'new', 'the file is there')

        def held(s, t):
            raise PermissionError(13, 'Access is denied')
        for retry in (True, False):
            try:
                W.replace_retrying(a, b, retry=retry, replace=held, wait=0.05)
                check(False, 'always held raises')
            except PermissionError:
                check(True, f'always held raises (retry={retry})')


if __name__ == '__main__':
    raise SystemExit(report([test_retry]))
