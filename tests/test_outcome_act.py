"""B1147a: a not-possible or partial outcome whose blocker an agent can act on (a configured device, a Simulator, a
setup step) is queued again by itself, and after 2 tries in a chain it closes with a history note: no Fix it card.
Replays iFizBox's outcome files T170, T168, F587, T165 and B648 (tests/fixtures/ifizbox_outcomes)."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402
from test_task_outcome import Conf  # noqa: E402

from agent_runner import option_tasks, outcome, outcome_triage  # noqa: E402

CASES = ('T170', 'T168', 'F587', 'T165', 'B648')
FIX = Path(__file__).resolve().parent / 'fixtures' / 'ifizbox_outcomes'


def _run(person: dict | None = None):
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.run = {'tools': {'iphone15': {'label': 'iPhone 15 Pro', 'check': 'true'}}}
        c.done.write_text('# Done\n' + ''.join(f'- [x] **{i}** task {i}\n' for i in (*CASES, 'F9')), encoding='utf-8')
        for i in CASES:
            shutil.copy(FIX / f'{i}.json', c.notes('outcome', f'{i}.json'))
        for i, o in (person or {}).items():
            c.notes('outcome', f'{i}.json').write_text(json.dumps(o), encoding='utf-8')
        added = []
        old = option_tasks._dir, outcome_triage._plan_add
        option_tasks._dir = lambda root=None: c.notes('option-tasks', 'x').parent
        outcome_triage._plan_add = lambda argv: added.append(argv) or f'T{900 + len(added)}'
        try:
            ids = [r[1] for r in outcome.asks(c)]
            hist = {p.stem: json.loads(p.read_text()) for p in c.notes('outcome-history', 'x').parent.glob('*.json')}
            return ids, added, hist
        finally:
            option_tasks._dir, outcome_triage._plan_add = old


def test_ifizbox_cases():
    ids, added, hist = _run()
    eq(ids, [], 'none of the iFizBox cases stays under Needs you')
    check(any('B648' in a[1] and a[0] == 'T' for a in added), f'B648 (first try) is queued again, got {added}')
    for i in ('T170', 'T165', 'T168', 'F587'):
        check(i in hist and 'tries' in hist[i].get('why', ''), f'{i}: closed with a one-line history note, got {hist.get(i)}')
    check(not any(i in a[1] for a in added for i in ('(T170)', '(T165)')), 'a chain past 2 tries is not queued again')


def test_person_stays():
    login = {'result': 'not possible', 'checks': [], 'leftover': '', 'filed': [], 'next': 'log in to App Store Connect again',
             'did': 'the upload needs a login', 'asked': 'Upload the build', 'settled': True}
    ids, _added, _hist = _run({'F9': login})
    eq(ids, ['outcome-F9'], 'a login still needs the person')


if __name__ == '__main__':
    sys.exit(report([test_ifizbox_cases, test_person_stays]))
