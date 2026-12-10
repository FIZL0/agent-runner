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


if __name__ == '__main__':
    sys.exit(report([test_each_act]))
