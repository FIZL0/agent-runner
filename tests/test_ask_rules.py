"""F840a: the question rules: each refusal, and the ready item's and by-hand check's options."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import ask_rules as R  # noqa: E402
from agent_runner import outcome, ui_model_need  # noqa: E402

fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    ok or fails.append(what)


def has(problems, word, what):
    check(any(word in p for p in problems), f'{what}: {problems}')


check(not R.line_problems(R.GOOD), 'the good example passes')
check(R.line_problems(R.BAD), 'the bad example is refused')
has(R.line_problems('DECIDE: Should the run keep old branches?'), 'no options', 'no options')
has(R.line_problems('DECIDE: Keep old branches? [Keep (recommended) / Delete / Not now]'), 'puts the choice off', 'padding')
has(R.line_problems('DECIDE: Keep old branches? [Keep them / keep them!]'), 'restates', 'a repeat')
has(R.option_problems([{'name': 'Fast', 'rec': True, 'why': 'x', 'plus': 'quick'}, {'name': 'Slow'}]), 'no + and -',
    'a trade-off with no minus')
has(R.option_problems([{'name': 'A', 'plus': 'p', 'minus': 'm', 'rec': True}, {'name': 'B', 'plus': 'p', 'minus': 'm'}]),
    'no "why"', 'recommended with no why')
has(R.line_problems('DECIDE: Keep it? [Delete / Keep (recommended)]'), 'first', 'recommended not first')
has(R.line_problems('BLOCKED: Run gitops.prune_branches() again; it failed'), 'underscores', 'jargon')
has(R.line_problems('CONFIRM: Check the `--dark` page'), 'backticks', 'backticks')
has(R.line_problems('DECIDE: ' + 'word ' * 30 + '[A / B]'), 'over 120', 'a long headline')
check(not R.line_problems('BLOCKED: Log in to Cloudflare again; wrangler_oauth failed: Authentication error'),
      'detail after the headline is allowed')
check(not R.line_problems('DECIDE: Pick a layout for the run page https://claude.ai/x'), 'a page holds the choice')
check(not R.line_problems('DECIDE: Pick a layout', has_sheet=True), 'a sheet holds the choice')
check(not R.line_problems('waits on the release'), 'no label: nothing to check')
row = {'label': 'READY', 'id': 'ready-F6'}
n = [a['label'] for a in ui_model_need.need_answers(row)]
check(1 <= len(n) <= 2 and 'Not now' not in n, f'a ready item has one or two options: {n}')
r = outcome.from_flags('fixed', ['the dark theme screenshot'], ['runner'])
r['idea'] = 'try it again'
b = outcome.buttons('F9', r)
check(1 <= len(b) <= 2, f'a by-hand check has one or two options: {b}')
# B1282: a CONFIRM/BLOCKED that asks a yes/no question is filed as a DECIDE with Yes/No buttons
q = R.yes_no_decide('CONFIRM: Should I use your link?')
check(q == 'DECIDE: Should I use your link? [Yes / No]', f'a question becomes a Yes/No DECIDE: {q}')
from agent_runner import need_detail as _nd
opts, _w = _nd.decide_options('B1282-none', R.headline(q) + ' [Yes / No]', q)
check([o.get('name') for o in opts] == ['Yes', 'No'], f'its card shows Yes and No: {opts}')
check(R.yes_no_decide('BLOCKED: Should I deploy it; the key expired').startswith('DECIDE: Should I deploy it? [Yes / No]; the'),
      'detail kept after the bracket')
check(R.yes_no_decide('CONFIRM: Check the dark page') == 'CONFIRM: Check the dark page', 'a check stays a CONFIRM')
check(R.yes_no_decide('DECIDE: Keep it? [A / B]') == 'DECIDE: Keep it? [A / B]', 'a DECIDE stays')
sys.exit(1 if fails else 0)
