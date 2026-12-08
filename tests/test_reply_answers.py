"""F676: a person's reply counts only as the answer passed explicitly (an option's name, a named answer), never by
yes/no words; a reply in words leaves the item waiting."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests._check import FAILED, check, eq  # noqa: E402

from agent_runner import chat_question as Q, control_misc as M, goal, plan_concepts as PC  # noqa: E402

# research question: the buttons choose, words do not
eq(PC.research_choice('Ship them'), 'ship', 'the Ship button')
eq(PC.research_choice('Ship them: looks fine'), 'ship', 'the button with words after it')
eq(PC.research_choice('Queue them as their own task'), 'queue', 'the Queue button')
for w in ('yes', 'ok go ahead', 'sure', 'merge', 'queue it', 'follow-up please'):
    eq(PC.research_choice(w), '', f'words decide nothing: {w}')
q = f'DECIDE: R5 changed code {PC.RESEARCH_BUTTONS}'
item = f'**R5** look into it — your answer ({q}): '
check(PC.research_ships(item + 'Ship them', 'R5'), 'an answer naming Ship ships')
check(not PC.research_ships(item + 'yes', 'R5'), 'a yes in words waits')
check(not PC.research_ships('**R5** look — you said: merge anyway', 'R5'), 'a note saying merge anyway decides nothing')

# a question about another project: only an option's name allows
qq = 'Queue the fix in other-proj? [Queue it in other-proj (recommended) / Not now]'
check(M.says_yes('Queue it in other-proj', qq, 'other-proj'), 'the option allows')
check(not M.says_yes('yes', qq, 'other-proj'), 'a yes word no longer allows')
check(not M.says_yes('Not now', qq, 'other-proj'), 'the declining option does not')

# a chat question: a named answer or an option name; no yes/no words, no word overlap
a = {'question': 'Check the windows machine?', 'options': [{'name': 'Check now'}, {'name': 'Skip'}]}
check(Q.answers(a, Q.answered_with('Check the windows machine?', 'whatever')), 'the named answer answers')
check(Q.answers(a, 'Check now'), 'an option name answers')
check(not Q.answers(a, 'yes'), 'yes in words waits')
check(not Q.answers(a, 'check them on the windows machine'), 'words about the subject wait')

# a goal: the review setting is passed, never read from the wording
with tempfile.TemporaryDirectory() as d:
    eq(goal.new_goal(Path(d), 'Make it fast, show me first')['review'], None, 'show me first is not read')
    g = goal.new_goal(Path(d), '--review show Make it fast')
    eq((g['review'], g['text']), ('show', 'Make it fast'), 'the flag sets it')
check(not hasattr(goal, 'review_from_wording'), 'the wording reader is gone')
sys.exit(1 if FAILED else 0)
