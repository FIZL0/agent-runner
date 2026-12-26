"""B1230: a check task's item about the runner's own state (an agent-runner upgrade, a restart, its version on a host,
run-log evidence) never reaches Needs you: the runner does it or watches for it; a version item closes by itself once
the installed version passes it."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import outcome, outcome_limits, outcome_triage  # noqa: E402

ITEMS = {
    'T193': {'asked': 'Upgrade agent-runner to 0.138.0 and restart', 'result': 'partial',
             'next': 'Upgrade agent-runner to 0.138.0 and restart the runner', 'checks': []},
    'T188': {'asked': 'Update agent-runner to 0.137.0 on omarchy-desktop', 'result': 'check skipped',
             'checks': ['Update agent-runner to 0.137.0 on omarchy-desktop and see `agent-runner --version`']},
    'T169': {'asked': 'Check a failing merge gets a repair session and lands',
             'result': 'not possible',
             'checks': ['check a failing merge gets a repair session and lands (run log: repaired then landed)']},
}


def test_none_reach_needs_you():
    outcome_triage._plan_add = lambda argv: ''  # nothing can be queued: the old code leaves them for a person
    try:
        for tid, o in ITEMS.items():
            r = outcome_triage.act(None, tid, o)
            check(not outcome.needs_person(r), f'{tid} does not reach Needs you: {r}')
    finally:
        outcome_triage._plan_add = None


def test_version_item_closes():
    eq(outcome_limits.version_of('Upgrade agent-runner to 0.138.0 and restart'), '0.138.0', 'version read')
    check(outcome_limits.version_passed('Upgrade agent-runner to 0.138.0', '0.142.0'), 'newer installed: passed')
    check(not outcome_limits.version_passed('Upgrade agent-runner to 0.150.0', '0.142.0'), 'older: not passed')
    r = outcome_triage.act(None, 'T193', ITEMS['T193'])
    check('installed' in r.get('note', '') or 'runner' in r.get('note', ''), f'note says why: {r.get("note")}')


def test_person_items_stay():
    check(not outcome_limits.runner_self('Log in to Cloudflare again'), 'a login is not the runner own state')
    check(not outcome_limits.runner_self('Upgrade the phone app to 2.0'), 'another app is not the runner')


if __name__ == '__main__':
    sys.exit(report([test_none_reach_needs_you, test_version_item_closes, test_person_items_stay]))
