"""F616: STATE's suspend_failed shows in status, under Needs you."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import status as St  # noqa: E402


def test_suspend_failed_line():
    eq(St.suspend_failed_line({}), '', 'no failure, no line')
    eq(St.suspend_failed_line({'suspend_failed': ''}), '', 'empty, no line')
    line = St.suspend_failed_line({'suspend_failed': 'suspend failed 3 times; staying awake'})
    check('suspend failed 3 times' in line and 'sleep' in line, line)


if __name__ == '__main__':
    sys.exit(report([test_suspend_failed_line]))
