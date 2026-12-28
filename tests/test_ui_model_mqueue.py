"""B1224: the merge queue counts as activity (no Stalled while gates or a repair run), and only the entry in a
repair session says 'Being repaired'; the rest wait for one."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _check import check, eq, report  # noqa: E402

from agent_runner import ui_model_mqueue as MQ  # noqa: E402
from agent_runner import ui_model_snapshot as S  # noqa: E402

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'

# gates running, no task slot busy: the merge queue is busy, so the run is not Stalled
gating = {'merge_queue': {'gates': 16, 'entries': [{'id': f'B{i}', 'state': 'testing' if i < 6 else 'pending',
                                                    'since': None} for i in range(10)]}}
eq(MQ.queue_busy(gating), 6, 'six gates running count as six busy')
say, _ = S.run_say('Running', 4, 0, MQ.queue_busy(gating), '', 3)
check(say != 'Stalled', f'gates running, no slot busy: not Stalled ({say!r})')
check('Stalled' == S.run_say('Running', 4, 0, MQ.queue_busy({}), '', 3)[0], 'nothing at all runs: still Stalled')

# three tasks out for a repair, one in the repair session
rep = {'merge_queue': {'gates': 2, 'entries': [{'id': 'A', 'state': 'repair', 'since': None},
                                               {'id': 'B', 'state': 'repair', 'since': None, 'repairing': True},
                                               {'id': 'C', 'state': 'repair', 'since': None}]}}
words = [r['words'] for r in MQ.merge_queue_rows(rep)['rows']]
eq(words, ['Waits for a repair', 'Being repaired', 'Waits for a repair'], 'one being repaired, two wait')
eq(MQ.queue_busy(rep), 1, 'a repair session counts as busy')

# the Work page's header under the merge rows no longer says 'finished, no slot busy'
js = (PAGE / '145-work.js').read_text()
check('finished, no slot busy' not in js, "Work page's merge header does not say 'finished, no slot busy'")

# B1267: entries held by the test run cap or paused are not gates running
held = {'merge_queue': {'gates': 8, 'entries': [{'id': 'A', 'state': 'testing', 'since': None},
                                                {'id': 'B', 'state': 'testing', 'since': None, 'wait': True},
                                                {'id': 'C', 'state': 'testing', 'since': None, 'wait': True},
                                                {'id': 'D', 'state': 'testing', 'since': None, 'paused': True}]}}
eq(MQ.merge_queue_rows(held)['running'], 1, 'only the gate really running counts')

sys.exit(report([]))
