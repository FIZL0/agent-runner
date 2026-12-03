#!/usr/bin/env python3
"""F630: Home's Audit button opens a new chat whose first message asks it to grill the codebase."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import guide as G  # noqa: E402
from _web import logic_js, in_tmp  # noqa: E402


def test_audit_button_f630(tmp: Path) -> None:
    page = W.PAGE.read_text(encoding='utf-8')
    check('class="chip homechips' not in page and 'data-about="audit">Audit<' in page, 'the Audit chip on home')
    check("a==='audit'" in page and 'AUDIT_ASK' in page, 'about() puts the grill ask in the box')
    check('Grilling the codebase' in G.topic('grill'), 'guide grill has the codebase audit')
    if not shutil.which('node'):
        return
    got = logic_js([['ctxKey', {'kind': 'audit'}], ['compose', {'kind': 'audit'}, 'Grill the codebase.', []],
                    ['sendReq', {'kind': 'audit'}, '', 'Grill the codebase.']])
    eq(got[:2], ['+audit', 'Grill the codebase.'], 'one new chat key, sent as written')
    eq(got[2], {'name': 'new_control', 'args': {'ask': 'Grill the codebase.'}}, 'starts a new control chat')
    check('AUDIT_ASK=\'Grill the codebase.' in page and 'guide grill' in page and 'numbered questions' in page,
          'the first message is the grill audit ask')


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_audit_button_f630)]))
