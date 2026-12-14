#!/usr/bin/env python3
"""B1127: the fence lets a session write its own tasks' journal folders in the plan clone, no other."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import tools  # noqa: E402

fails = 0


def check(ok, what):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += not ok


j = Path('/tmp/plan-clone/journal')
own = tools.own_journal
check(own(j / '2026-12-11-F7-lab-server' / 'journal.md', j, 'F7'), "a slot writes its own task's journal")
check(not own(j / '2026-12-11-F8-x' / 'journal.md', j, 'F7'), "and not another task's")
check(not own(j.parent / 'TODO.md', j, 'F7'), 'nor the rest of the plan clone')
check(own(j / '2026-12-11-T2-mate' / 'journal.md', j, 'T1,T2'), "a combined session writes its partner's journal")
check(not own(j / '2026-12-11-T3-other' / 'journal.md', j, 'T1,T2'), "but not a third task's")
check(not own(j / '2026-12-11-T12-x' / 'journal.md', j, 'T1,T2'), 'and an id prefix is not a match')
sys.exit(1 if fails else 0)
