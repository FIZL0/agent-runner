"""B1281: anything an agent can do with a tool here is tried by an agent before a person is asked: by-hand checks a
[run.tools] entry can run leave the saved list (a failed plan add is retried at the next settle), a CONFIRM or
BLOCKED a tool can settle is refused, a tried check keeps its reason, and a real choice still goes to the person."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import done_refusals, outcome, outcome_triage  # noqa: E402

TOOLS = {'iphone15': {'label': 'iPhone 15 Pro', 'check': 'true'}, 'simulator': {'label': 'iOS simulator', 'check': 'true'}}
IFIZBOX = {  # the iFizBox lines seen on Try these by hand, saved and settled before B1281
    'B745': 'Tap Start on the iPhone and see the timer count down',
    'B764': 'On the phone, open the Lite app and see the list load',
    'B766': 'Tap Pair on the iPhone: tried iPhone 15 Pro, it cannot reach the Bluetooth scale',
    'B768': 'See the alert ring on the iPhone when the timer ends',
    'B757': 'The iPad layout shows two columns side by side',
    'B770': 'Listen to the speaker and hear the beep'}


def test_saved_list():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.run = {'tools': TOOLS}
        saved = {'items': {t: {'title': 't', 'settled': True, 'checks': [ch]} for t, ch in IFIZBOX.items()},
                 'shelved': False, 'resorted': 'F846'}
        outcome._file(c, outcome.HAND).write_text(json.dumps(saved), encoding='utf-8')
        added, ok = [], [False]
        outcome_triage._plan_add = lambda argv: (added.append(argv) or f'T{len(added)}') if ok[0] else ''
        try:
            done = set(IFIZBOX)
            outcome_triage.settle_hand(c, done)
            eq(len(outcome._read(c, outcome.HAND)['items']), 6, 'plan add failed: the checks stay for now')
            ok[0] = True
            outcome_triage.settle_hand(c, done)
            left = outcome._read(c, outcome.HAND)['items']
            eq(sorted(left), ['B766', 'B770'], f'the failed plan add is retried; tool checks leave, got {left}')
            check('tried iPhone 15 Pro' in left['B766']['checks'][0], 'a tried check stays with its reason')
            eq(len(added), 4, f'four check tasks for an agent on a tool, got {added}')
            check(any('iOS simulator' in a[1] for a in added if 'iPad' in a[1]), 'the iPad check goes to the simulator')
            outcome_triage.settle_hand(c, done)
            eq(len(added), 4, 'not queued again')
        finally:
            outcome_triage._plan_add = None


def test_new_check_retried():
    """A by-hand check whose plan add fails at filing is retried at the next settle."""
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        c.run = {'tools': TOOLS}
        c.done.write_text('# Done\n- [x] **B800** t\n', encoding='utf-8')
        added, ok = [], [False]
        outcome_triage._plan_add = lambda argv: (added.append(argv) or 'T1') if ok[0] else ''
        try:
            outcome.keep_by_hand(c, 'B800', ['tap Save on the iPhone'], 't')
            eq(len(outcome.by_hand(c)), 1, 'kept while it cannot be queued')
            ok[0] = True
            outcome.asks(c)
            eq(outcome.by_hand(c), [], 'queued at the next settle')
        finally:
            outcome_triage._plan_add = None


def test_blocked_refused():
    r = outcome.blocked_tool_refusal
    check(r('CONFIRM: Tap Start on the iPhone and see the timer', TOOLS), 'a CONFIRM a tool can settle is refused')
    check(r('BLOCKED: Open the iPad app and sign in', TOOLS), 'a BLOCKED a tool can settle is refused')
    check(r('CONFIRM: Tap Start on the iPhone: tried iPhone 15 Pro, its screen is locked by a passcode', TOOLS) is None,
          'what was tried and why it could not work: it goes to the person')
    check(r('DECIDE: Should the iPhone app show the timer big? [Big / Small]', TOOLS) is None, 'a real choice stays theirs')
    check(r('CONFIRM: Tap Start on the iPhone', {}) is None, 'no tool here: the person')
    old = done_refusals._tools_here
    done_refusals._tools_here = lambda: TOOLS
    try:
        a = SimpleNamespace(id='B9', blocked='CONFIRM: Tap Start on the iPhone and see the timer')
        check(done_refusals.outcome_refusal(a), 'done --blocked refuses it')
    finally:
        done_refusals._tools_here = old


if __name__ == '__main__':
    sys.exit(report([test_saved_list, test_new_check_retried, test_blocked_refused]))
