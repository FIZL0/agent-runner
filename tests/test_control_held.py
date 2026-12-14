"""F722: a person's reply reaches the merge as the value they chose (a button's name), never guessed from yes/no
words; and a short reply held by a control session is never matched as "sent again" elsewhere."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests._check import FAILED, check, eq  # noqa: E402

from agent_runner import control_held as H, plan_concepts as PC  # noqa: E402

q = f'DECIDE: R9 changed code {PC.RESEARCH_BUTTONS}'
item = f'**R9** look into it — your answer ({q}): '
# the value passed through: each button's name is the choice
eq(PC.research_choice(PC.SHIP), 'ship', 'the Ship value')
eq(PC.research_choice(PC.QUEUE), 'queue', 'the Queue value')
check(PC.research_ships(item + PC.SHIP, 'R9'), 'a reply passed as the Ship value lands the code')
check(not PC.research_ships(item + PC.QUEUE, 'R9'), 'a reply passed as the Queue value holds it')
# no word lists: words are no value
for w in ('yes', 'ship it', 'not', 'queue', 'ok'):
    eq(PC.research_choice(w), '', f'no guess from words: {w}')
    check(not PC.research_ships(item + w, 'R9'), f'a reply in words waits: {w}')
# the last value wins
check(not PC.research_ships(f'{item}{PC.SHIP} — your answer ({q}): {PC.QUEUE}', 'R9'), 'a later Queue wins')

# control_held compares a message by its own words only
eq(H.norm('  Ship   THEM '), 'ship them', 'norm keeps the words, not spaces or case')
check(H.same({'norm': 'ship them', 'files': []}, {'norm': 'ship them', 'files': []}), 'same value, same message')

sys.exit(1 if FAILED else 0)
