"""F851: a 'Try these by hand' list settled before F846's rule is sorted again once: the checks an agent can do become
queued tasks and leave the list; only checks that need a person's hands on a real device stay."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import outcome, outcome_triage  # noqa: E402


def test_resort():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        added = []
        outcome_triage._plan_add = lambda argv: added.append(argv) or f'T{len(added)}'
        try:
            saved = {'items': {
                'F1': {'title': 'Share sheet', 'settled': True, 'checks': [
                    'Find where the old install lives and remove it',
                    'Map the save file formats the tool reads',
                    'Land the code left on wip/F1',
                    'Tap Share on the iPhone and see the sheet open']},
                'F2': {'title': 'Sync', 'settled': True, 'checks': ['Check the sync log on the NAS']},
                'F3': {'title': 'Open', 'settled': True, 'checks': ['Rerun the import']}}, 'shelved': False}
            outcome._file(c, outcome.HAND).write_text(json.dumps(saved), encoding='utf-8')
            outcome_triage.settle_hand(c, {'F1', 'F2'})
            r = outcome._read(c, outcome.HAND)
            eq(r['items']['F1']['checks'], ['Tap Share on the iPhone and see the sheet open'], 'only the iPhone check stays')
            check('F2' not in r['items'], 'a list left empty goes')
            eq(r['items']['F3']['checks'], ['Rerun the import'], 'a task not landed is left alone')
            eq(len(added), 4, 'four agent checks queued')
            check(all(a[0] == 'T' and '--after' in a for a in added), 'queued as check tasks after the task')
            outcome_triage.settle_hand(c, {'F1', 'F2', 'F3'})
            eq(len(added), 4, 'the re-sort runs once')
        finally:
            outcome_triage._plan_add = None


if __name__ == '__main__':
    sys.exit(report([test_resort]))
