"""B1053: an outcome item carries its task's whole title."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, has, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome  # noqa: E402

LONG = ('Needs you item title is cut short. ' + 'Second sentence words ' * 12).strip()



def test_whole_title():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text(f'# Done\n- [x] **B523** {LONG} (user 2026-01-01: \'x\') | files: app.py\n', encoding='utf-8')
        old = option_tasks._dir
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'B523', 'B523 no way', outcome.from_flags('not-possible'))
            rows = [r for r in outcome.asks(c) if r[1] == 'outcome-B523']
            eq(rows[0][5], LONG, 'the whole title, without its | fields and dated aside')
        finally:
            option_tasks._dir = old
    eq(outcome.whole_title('**Fix** the `x` thing. More | files: a'), 'Fix the x thing. More', 'whole_title')


def test_rollup():
    """F798: three by-hand checks waiting on one missing thing file one setup task, not three by-hand lines."""
    from agent_runner import outcome_triage
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F1** a\n- [x] **F2** b\n- [x] **F3** c\n- [x] **F4** d\n', encoding='utf-8')
        added, old = [], outcome_triage._plan_add
        outcome_triage._plan_add = lambda argv: (added.append(argv), f'T{len(added)}')[1]
        try:
            outcome.keep_by_hand(c, 'F1', ['stream a game from the windows-vm'], 'a')
            outcome.keep_by_hand(c, 'F2', ['pair the controller in the windows-vm', 'look at the colours'], 'b')
            eq(added, [], 'two checks on one missing machine: still listed')
            outcome.keep_by_hand(c, 'F3', ['Apollo login on windows-vm'], 'c')
            eq(len(added), 1, 'the third files one setup task')
            has(added[0][1], 'Set up windows-vm', 'the task sets the machine up')
            has(added[0][1], 'Apollo login on windows-vm', 'it carries the checks')
            rows = outcome.by_hand(c, {'F1', 'F2', 'F3', 'F4'})
            eq([r[2] for r in rows], ['look at the colours'], 'only the other check stays on the list')
            outcome.keep_by_hand(c, 'F4', ['windows-vm once more', 'tap it on the phone', 'and on the phone again',
                                           'the phone a third time'], 'd')
            eq(len(added), 1, 'a later check for it joins the filed task; a phone in hand files no setup task')
            check('windows-vm once more' not in [r[2] for r in outcome.by_hand(c, {'F4'})], 'and leaves the list')
        finally:
            outcome_triage._plan_add = old


def test_forbidden_by_hand():
    """B1143: a skipped check that needs a resource the project's rules forbid goes on the by-hand list only."""
    from agent_runner import outcome_triage
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.root = Path(t)
        c.run = {'rules': '', 'tools': {'windows-vm': {'label': 'Windows VM'}}}
        (c.root / 'AGENTS.md').write_text('# rules\n- Never start windows-vm: it takes the whole machine.\n', encoding='utf-8')
        c.done.write_text('# Done\n- [x] **T38** Apollo checks\n- [x] **T39** more\n', encoding='utf-8')
        c.todo.write_text('# TODO\n- [ ] **T40** the rest\n', encoding='utf-8')
        added, old, olddir = [], outcome_triage._plan_add, option_tasks._dir
        outcome_triage._plan_add = lambda argv: (added.append(argv), f'T{90 + len(added)}')[1]
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        try:
            outcome.on_done(c, 'T38', 'T38 x', outcome.from_flags('partial', ['Apollo stream in windows-vm'], ['runner'],
                                                                   filed='T40'))
            check('windows-vm' not in c.todo.read_text(encoding='utf-8'), 'not moved onto the follow-up')
            outcome.on_done(c, 'T39', 'T39 x', outcome.from_flags('fixed', ['pair a pad on windows-vm'], ['person']))
            eq(added, [], 'no task filed for the banned VM')
            eq(sorted(r[2] for r in outcome.by_hand(c, {'T38', 'T39'})),
               ['Apollo stream in windows-vm', 'pair a pad on windows-vm'], 'both on the by-hand list')
        finally:
            outcome_triage._plan_add, option_tasks._dir = old, olddir


def test_loose_tool_match():
    """B1147b: iFizBox's checks name its tools loosely (15 Pro, Simulator, iOS WebKit, Lite app, phone); they go to
    agent tasks on the configured tool, not the by-hand list."""
    from agent_runner import outcome_triage
    tools = {'iphone15': {'label': 'iPhone 15 Pro'}, 'iphone7': {}, 'simulator': {'label': 'iOS Simulator'}}
    want = {'tap Play on the 15 Pro': 'iPhone 15 Pro', 'the menu in Simulator': 'iOS Simulator',
            'the page in iOS WebKit': 'iPhone 15 Pro', 'open the Lite app and load a disc': 'iPhone 15 Pro',
            'rotate the phone': 'iPhone 15 Pro', 'swipe on iPhone': 'iPhone 15 Pro', 'boot on iphone7': 'iphone7'}
    for ch, tool in want.items():
        eq(outcome.tool_for(ch, tools), tool, f'{ch!r} -> {tool}')
    eq(outcome.tool_for('the colours look right', tools), '', 'a plain look names no tool')
    eq(outcome.tool_for('rotate the phone', {'pi': {'label': 'Raspberry Pi'}}), '', 'no iPhone tool: the phone is by hand')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.run = {'rules': '', 'tools': tools}
        added, old = [], outcome_triage._plan_add
        outcome_triage._plan_add = lambda argv: (added.append(argv), f'T{90 + len(added)}')[1]
        try:
            outcome.keep_by_hand(c, 'F5', list(want), 'x')
            eq(len(added), len(want), 'each check is an agent task')
            eq(outcome.by_hand(c, {'F5'}), [], 'none on the by-hand list')
        finally:
            outcome_triage._plan_add = old


if __name__ == '__main__':
    sys.exit(report([test_whole_title, test_rollup, test_forbidden_by_hand, test_loose_tool_match]))
