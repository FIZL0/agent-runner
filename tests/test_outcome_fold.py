"""F793: Needs you items that wait on the same cause fold into one card."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import outcome_fold, outcome_triage  # noqa: E402


def test_fold():
    a = {'id': 'x1', 'label': 'BLOCKED', 'what': 'BLOCKED: Fix GitHub Actions billing; builds stop', 'title': 'A'}
    b = {'id': 'x2', 'label': 'BLOCKED', 'what': 'BLOCKED: Fix the GitHub Actions billing now', 'title': 'B'}
    c = {'id': 'x3', 'label': 'DECIDE', 'what': 'DECIDE: pick', 'title': 'C'}
    out = outcome_fold.fold_same_cause([a, b, c])
    eq([n['id'] for n in out], ['x1', 'x3'], 'same cause folds')
    eq(out[0]['folded'][0]['id'], 'x2', 'listed under the first')
    check(outcome_triage.folded is outcome_fold.folded, 're-export is the same dict')
    eq(outcome_fold.folded, {'x1': ['x2']}, 'answer ids')


if __name__ == '__main__':
    sys.exit(report([test_fold]))
