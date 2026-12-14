"""B1069: every action on an outcome-* card under Needs you works: its task text loads (no 'a task id (F83), not
outcome-B1021'), Later shelves it, Chat and Why take its id, and Drop (which would drop a plan task) is not offered."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import outcome  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import ui_model_controls as UC  # noqa: E402
from agent_runner import ui_model_need as UN  # noqa: E402

ROW = {'label': 'OUTCOME', 'id': 'outcome-B1021', 'what': 'Left to do: x', 'ask': 'x', 'options': [outcome.CLOSE]}
HAND = {**ROW, 'id': 'outcome-by-hand'}


def test_each_act():
    calls = []
    old_call, old_label = U.call, U.need_label
    U.call = lambda argv, *a, **k: calls.append(list(argv)) or {'ok': True, 'out': 'text of it', 'argv': argv}
    U.need_label = lambda tid: 'OUTCOME' if tid.startswith(outcome.PREFIX) else ''
    try:
        for row in (ROW, HAND):
            acts = UC.row_acts('need', row)
            check('need_drop' not in acts, f'{row["id"]}: no Drop (it drops plan tasks), got {acts}')
            for key in acts:
                c = UC.run_control_of(key)
                if c.get('argv'):
                    try:
                        argv = UC.control_argv(key, tid=row['id'])
                    except ValueError as e:
                        check(False, f'{row["id"]} {key}: {e}')
                        continue
                    eq(argv[:2], ['plan', 'shelve'], f'{key} shelves the outcome item')
            r = UN.task_text(row['id'])
            check(r['ok'], f'{row["id"]}: its task text loads, got {r}')
            check(UN.need_id_ok(row['id']), f'{row["id"]}: chat and why take its id')
        check(['plan', 'B1021'] in calls, f'the task text is its task\'s, got {calls}')
    finally:
        U.call, U.need_label = old_call, old_label


def test_check_only_card():
    """F746: a skipped-check-only outcome has no Fix it button, and its title names the check."""
    import tempfile
    from test_task_outcome import Conf
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.done.write_text('# Done\n- [x] **F9** Make the page nicer | files: a.py\n', encoding='utf-8')
        r = outcome.from_flags('fixed', ['the dark theme screenshot'], ['runner'])
        r['files'] = ['a.py']
        outcome._file(c, 'F9').write_text(__import__('json').dumps(r), encoding='utf-8')
        card = outcome.card(c, 'F9')
        check(outcome.FIX not in card['options'], f'no Fix it, got {card["options"]}')
        eq(card['options'][:2], ['It is fine', 'Queue a task to check it'], 'buttons say what happens')
        eq(card['title'], 'Check: the dark theme screenshot', 'the title names the check')
        added = []
        old = outcome._plan_add
        outcome._plan_add = lambda argv: added.append(argv) or 'T99'
        try:
            said = outcome.close('outcome-F9', c, 'Queue a task to check it')
        finally:
            outcome._plan_add = old
        check('T99' in said and added and added[0][0] == 'T' and 'dark theme' in added[0][1], f'{said} {added}')
    failed = outcome.from_flags('partial', next='more')
    check(outcome.FIX in outcome.buttons('F9', failed), 'Fix it stays where something failed')


def test_false_outcomes():
    """F772: a run check, a by-hand step an agent can do, and a follow-up named only in the message make no item."""
    import tempfile
    from test_task_outcome import Conf
    check(outcome.tool_refusal(['ran it, passes; filed B4'], ['runner'], {}) is not None, 'a check that ran is refused')
    check(outcome.tool_refusal(['ran with a real agent, B kept'], ['runner'], {}) is not None, 'ran with: refused')
    why = outcome.tool_refusal(['take a dark screenshot of the page'], ['person'], {}) or ''
    check('yourself' in why, f'screenshot by hand refused, got {why!r}')
    check(outcome.tool_refusal(['tap the button on the iPhone'], ['device'], {}) is None, 'a real device step stays')
    eq(outcome.filed_in('F20 partial: variations moved to F22', 'F20'), ['F22'], 'moved to counts as filed')
    eq(outcome.filed_in('ran it; filed B4 and B5', 'T18'), ['B4', 'B5'], 'filed counts')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.todo.write_text('# Todo\n- [ ] **F22** variations | files: a.py\n', encoding='utf-8')
        c.done.write_text('# Done\n- [x] **F20** Thing | files: a.py\n', encoding='utf-8')
        said = outcome.on_done(c, 'F20', 'F20 partial: variations moved to F22', outcome.from_flags('partial', next='x'))
        check('not under Needs you' in said, f'goes to history, got {said!r}')
        check(not outcome._file(c, 'F20').exists(), 'no Needs you item')


if __name__ == '__main__':
    sys.exit(report([test_each_act, test_check_only_card, test_false_outcomes]))
