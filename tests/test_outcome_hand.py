"""F794: the by-hand list is shorter: duplicate checks collapse, and a check a configured shared tool can run is
queued as a check task instead of being listed."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import outcome, outcome_triage  # noqa: E402


def test_shorter():
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.run = {'tools': {'iphone15': {'label': 'iPhone 15 Pro', 'check': 'true'}}}
        c.done.write_text('# Done\n- [x] **F1** a\n- [x] **F2** b\n', encoding='utf-8')
        added = []
        outcome_triage._plan_add, old = (lambda argv: added.append(argv) or 'T9'), outcome_triage._plan_add
        try:
            outcome.keep_by_hand(c, 'F1', ['Listen to the speaker.', 'tap Save on the iPhone 15 Pro'], 'a')
            outcome.keep_by_hand(c, 'F2', ['listen to the speaker', 'listen to the speaker!'], 'b')
            eq([r[2] for r in outcome.by_hand(c, {'F1', 'F2'})], ['Listen to the speaker.'], 'duplicates collapse')
            eq(len(added), 1, f'the iPhone check became a task, got {added}')
            check('iPhone 15 Pro' in added[0][1] and added[0][0] == 'T', 'a check task on the tool')
        finally:
            outcome_triage._plan_add = old


if __name__ == '__main__':
    sys.exit(report([test_shorter]))
