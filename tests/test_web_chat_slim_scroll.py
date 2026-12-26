"""The run page, a session: reading back while scrolling down keeps the slim row (B1237).

    python3 tests/test_web_chat_slim_scroll.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report
from _web import logic_js

from agent_runner import web as W  # noqa: E402


def test_down_mid_history_stays_slim_b1237() -> None:
    """Scrolled back, a down scroll keeps the slim row; up still hides the dock at once; at the end down brings it back."""
    if not shutil.which('node'):
        print('  (no node here: the feedBars test is skipped)')
        return
    got = logic_js([['feedBars', 40, {'slim': True, 'run': 0, 'jump': True}],
                    ['feedBars', 40, {'slim': True, 'run': 0, 'jump': False}],
                    ['feedBars', -8, {'slim': False, 'run': 0, 'jump': True}],
                    ['feedBars', 40, {'slim': True, 'run': 0, 'jump': False}, True]])
    eq([x['slim'] for x in got], [True, False, True, True], 'mid-history down stays slim; at the end it comes back; up hides it; history read back stays slim')


def test_hover_and_end_show_dock_b1237() -> None:
    page = W.PAGE.read_text(encoding='utf-8')
    check("feedBars(px,FD,true)" in page, 'the history read back passes that it is scrolled back')
    check("data-slimbox" in page and "slimHover" in page, 'hovering the slim row brings the dock back')
    check("if(ended&&FD.slim)feedSlim(false)" in page and "pastLive" in page, 'reaching the end brings the dock back')


if __name__ == '__main__':
    raise SystemExit(report([test_down_mid_history_stays_slim_b1237, test_hover_and_end_show_dock_b1237]))
