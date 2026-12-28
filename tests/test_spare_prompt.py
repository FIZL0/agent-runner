"""F823b: the (spare) task's brief and done's refusal of product code in its diff."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import spare_prompt as SP  # noqa: E402
from agent_runner.spare import TEXT  # noqa: E402

FAIL = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAIL.append(name)


LS = ['# Tasks', f'- [ ] **R9** {TEXT} | files: docs/spare/**', '- [ ] **F1** plain task']

check('a (spare) task is told apart', SP.is_spare('R9', LS) and not SP.is_spare('F1', LS))
b = SP.prompt('R9', './run')
for want in ('Needs you', 'more than 7 days', 'Never answer for the person', 'DONE.md', 'dropped',
             'one DECIDE', 'none starts before', 'docs/spare/R9.md', 'never max', 'No product code',
             'open issues or pull requests', 'security'):
    check(f'brief says {want!r}', want in b)
for kind in ('proposal', 'deep'):
    bb = SP.prompt('R9', './run', kind)
    check(f'B1277b: {kind} brief: never a second question about an item under Needs you',
          'Never ask about an item already under Needs you' in bb and './run plan note' in bb)
check('refuses product code', 'agent_runner/x.py' in (SP.refusal('R9', ['agent_runner/x.py', 'docs/spare/R9.md'],
                                                                 'plan', 'done', LS) or ''))
check('findings, journal, plan, changelog pass',
      SP.refusal('R9', ['docs/spare/R9.md', 'journal/a/README.md', 'plan/TODO.md', 'CHANGELOG.md'], 'plan', 'done', LS)
      is None)
check('plan at the root: TODO.md passes, README not',
      SP.product_files(['TODO.md', 'README.md'], '') == ['README.md'])
check('not a (spare) task: no refusal', SP.refusal('F1', ['agent_runner/x.py'], 'plan', 'done', LS) is None)
# B1216, B1222: a (spare) proposal is a plain decision card whose markdown (headings, lists) the card renders
import json  # noqa: E402
import tempfile  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from agent_runner import need_detail as N, state as S  # noqa: E402

check('B1216: brief says never publish-page', 'Never publish it with' in b)
check('B1222: brief puts the markdown in the ask file\'s "text"', 'ask file\'s "text"' in b)
MD = '# Proposal\n\nWhy it matters.\n\n## Options\n\n- Do A\n- Do B\n'
with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    (root / 'docs/spare').mkdir(parents=True)
    (root / 'docs/spare/R9.md').write_text(MD, encoding='utf-8')
    notes = root / 'notes'
    (notes / 'asks').mkdir(parents=True)
    (notes / 'asks/R9.json').write_text(json.dumps({'summary': 'Pick one.'}), encoding='utf-8')
    old = S.C
    S.C = SimpleNamespace(notes=lambda *a: notes.joinpath(*a))
    try:
        SP.card_text('R9', root, notes / 'asks/R9.json', LS)
        d = N.asks_file('R9')
        SP.card_text('F1', root, notes / 'asks/F1.json', LS)
    finally:
        S.C = old
    check('B1222: the card text keeps the findings\' headings and lists',
          '## Options' in d.get('text', '') and '\n- Do A' in d.get('text', ''))
    check('B1222: the summary stays', d.get('summary') == 'Pick one.')
    check('B1222: not a (spare) task: no ask file written', not (notes / 'asks/F1.json').exists())
sys.exit(1 if FAIL else 0)
