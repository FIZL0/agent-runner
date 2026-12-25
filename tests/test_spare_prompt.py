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
check('refuses product code', 'agent_runner/x.py' in (SP.refusal('R9', ['agent_runner/x.py', 'docs/spare/R9.md'],
                                                                 'plan', 'done', LS) or ''))
check('findings, journal, plan, changelog pass',
      SP.refusal('R9', ['docs/spare/R9.md', 'journal/a/README.md', 'plan/TODO.md', 'CHANGELOG.md'], 'plan', 'done', LS)
      is None)
check('plan at the root: TODO.md passes, README not',
      SP.product_files(['TODO.md', 'README.md'], '') == ['README.md'])
check('not a (spare) task: no refusal', SP.refusal('F1', ['agent_runner/x.py'], 'plan', 'done', LS) is None)
sys.exit(1 if FAIL else 0)

# B1216: a (spare) proposal is a plain decision card, never a published page (concept card with an embed)
from agent_runner import spare_prompt as _sp
assert 'Never publish it with' in _sp.PROMPT and 'ask file\'s "summary"' in _sp.PROMPT, 'B1216 prompt'
print('ok B1216')
