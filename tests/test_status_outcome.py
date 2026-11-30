"""F571: status and since list tasks that landed partial, not possible or with a check skipped apart from done."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, git, has, report  # noqa: E402

from agent_runner import status as St  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner.state import EV_LANDED  # noqa: E402


class Conf:
    def __init__(self, d: Path):
        self.d = d

    def notes(self, *parts):
        p = self.d / 'notes' / Path(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


TITLES = {'B523': 'Opening an .ipa from Files', 'B9': 'Fixed thing'}


def ev(stamp, tid):
    return json.dumps({'time': stamp, 'kind': EV_LANDED, 'id': tid})


def test_gist_and_files():
    eq(St.outcome_gist({'result': 'not possible', 'checks': [], 'leftover': 'kept Choose'}),
       'not possible, kept Choose', 'not possible with its leftover')
    eq(St.outcome_gist({'result': 'check skipped', 'checks': ['screenshot']}), 'check skipped: screenshot', 'check')
    eq(St.outcome_gist({'result': 'fixed', 'checks': []}), '', 'fixed has no gist')
    eq(St.outcome_gist({'result': 'fixed', 'leftover': 'a build'}), '', 'fixed with a leftover is plain done')
    with tempfile.TemporaryDirectory() as t:
        c = Conf(Path(t))
        c.notes('outcome', 'B523.json').write_text(json.dumps({'result': 'not possible', 'leftover': 'kept Choose'}))
        c.notes('outcome', 'B9.json').write_text(json.dumps({'result': 'fixed'}))
        eq(St.landed_outcomes(c), {'B523': 'not possible, kept Choose'}, 'only the not-fixed outcome')


def test_since_and_status():
    out = {'B523': 'not possible, kept Choose'}
    now = dt.datetime(2026, 11, 30, 12, 0)
    start = now - dt.timedelta(hours=2)
    lines = [ev('2026-11-30T11:00:00', 'B523'), ev('2026-11-30T11:10:00', 'B9')]
    text, _ = St.since_digest(lines, start, TITLES, now, outcomes=out)
    has(text, 'Not fixed:', 'digest has its own group')
    has(text, r'  B523 Opening an \.ipa from Files: not possible, kept Choose', 'digest line with gist')
    landed = text.split('Landed:')[1].split('Not fixed:')[0]
    check('B9' in landed and 'B523' not in landed, f'fixed one plain under Landed: {text!r}')
    full, _ = St._since_events(lines, start, TITLES, now, False, outcomes=out)
    has(full, r'\[B523\]: not possible, kept Choose', '--all names the outcome')
    check('[B9]:' not in full, 'fixed one plain in --all')
    eq(St.outcome_lines(out, TITLES), ['Not fixed:', '  B523 Opening an .ipa from Files: not possible, kept Choose'],
       'status lines')
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / 'proj'
        (d / 'plan').mkdir(parents=True)
        (d / 'plan/TODO.md').write_text('# TODO\n', encoding='utf-8')
        (d / 'plan/DONE.md').write_text('# DONE\n', encoding='utf-8')
        git(d, 'init', '-q', '-b', 'main')
        S.init(d)
        s = St.status_text(False, {}, [], TITLES, 0, outcomes=out)
        check('B9' not in s, 'a fixed task is not under Not fixed in status')
        has(s, r'B523 Opening an \.ipa from Files: not possible, kept Choose', 'status shows the line')
        check('Not fixed' not in St.status_text(False, {}, [], TITLES, 0, outcomes={}), 'no outcome, no group')


if __name__ == '__main__':
    sys.exit(report([test_gist_and_files, test_since_and_status]))
