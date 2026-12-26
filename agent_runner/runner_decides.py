"""F840b: Runner decides, on a DECIDE or concept card under Needs you: the person hands the choice back. The task
reopens with its recommended option as the answer (or, when no option is marked, with the words that ask the agent
for its best pick), and a note that asks the agent to say in its journal and in what /since shows that the runner
decided."""

from __future__ import annotations

from agent_runner.ui_model_lazy import U

LABELS = ('DECIDE', 'CONCEPT')
NOTE = ('Runner decides: the person left this choice to you. Go with this option, and write in your journal and '
        'your summary (what /since shows) that the runner decided it.')
BEST = 'Runner decides: go with your best pick'
BEST_NOTE = ('The person left this choice to you and no option was marked recommended: go with your best pick, and '
             'write in your journal and your summary (what /since shows) which one and that the runner decided it.')


def fits(row: dict) -> bool:
    """Runner decides shows on a DECIDE or concept card (not on a pick sheet: its several questions are no one pick)."""
    return isinstance(row, dict) and row.get('label') in LABELS and not row.get('picks')


def recommended(row: dict) -> str:
    """The value of `row`'s recommended answer, '' when none is marked."""
    answers = row.get('answers') if 'answers' in row else U.need_answers(row)
    for a in answers or []:
        if a.get('rec'):
            return a['value']
    if row.get('label') == 'CONCEPT':  # a concept's answers carry no mark: its page's options do
        opts = U.concept_options(row.get('copy') or U.concept_copy(row.get('concept') or ''))
        vals = [a['value'] for a in answers or []]
        for j, o in enumerate(opts):
            if o.get('rec') and j < len(vals):
                return vals[j]
    return ''


def runner_decides(tid: str, wait: bool = True) -> dict:
    """The control's action: answer `tid` with its recommended option and the note, or ask for the agent's best pick."""
    row = U.need_row(tid)
    if not row:
        return {'ok': False, 'code': 1, 'out': f'{tid} no longer needs you (answered already?)', 'argv': []}
    if not fits(row):
        return {'ok': False, 'code': 1, 'out': f'Runner decides: {tid} is no choice between options', 'argv': []}
    if rec := recommended(row):
        return U.answer(tid, rec, button=True, note=NOTE)
    return U.answer(tid, BEST, note=BEST_NOTE)
