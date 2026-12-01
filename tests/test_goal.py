"""Goal mode's data and words (agent_runner/goal.py)."""
import sys
import tempfile
from pathlib import Path

from _check import FAILED, check, eq

from agent_runner import goal

eq(goal.review_from_wording('Make it like Notion, show me before merging'), 'show', 'show me before merging')
eq(goal.review_from_wording('Make the app faster'), None, 'no wording: project setting')
eq(goal.review_for({'review': None}, 'merge'), 'merge', 'follows project')
eq(goal.review_for({'review': 'show'}, 'merge'), 'show', 'goal overrides')
eq(goal.parity_reference('I want this to be like Things 3'), 'Things 3', 'like X')
eq(goal.parity_reference('reverse engineer the Fitbit app'), 'the Fitbit app', 'reverse engineer X')
check(goal.goal_shaped('I want this to be like Things 3'), 'goal-shaped')
check(not goal.goal_shaped('fix the typo in README'), 'not goal-shaped')
check(not goal.goal_shaped('make the button look like the other one'), 'small like is not a goal')
eq(goal.parity_reference('I want it to be like Things 3,and fast'), 'Things 3', 'comma without space')
check('[Make it a goal (recommended) / Just queue tasks]' in goal.suggest_decide('be like X'), 'decide buttons')
eq(goal.chat_command('/goal be like X'), 'be like X', '/goal')
eq(goal.chat_command('/goal'), None, '/goal empty')
eq(goal.chat_command('hello /goal x'), None, 'not a command')

with tempfile.TemporaryDirectory() as d:
    g = goal.new_goal(Path(d), 'I want this to be like Things 3, let me check first', now=1.0)
    eq(g['id'], 'G1', 'first id')
    eq(g['review'], 'show', 'review from wording')
    eq([s['kind'] for s in g['steps']], ['R', 'R', 'T', 'R'], 'parity steps')
    check('spec' in g['steps'][1]['text'] and 'side-by-side' in g['steps'][2]['text'], 'steps words')
    g2 = goal.new_goal(Path(d), 'Ship the iOS app', review='merge')
    eq((g2['id'], g2['steps'], g2['review']), ('G2', [], 'merge'), 'plain goal')
    goal.mark(Path(d), 'G1', task='R1')
    goal.mark(Path(d), 'G2', state='met')
    eq([x['id'] for x in goal.open_goals(Path(d))], ['G1'], 'open goals')
    eq(goal.load(Path(d))[0]['tasks'], ['R1'], 'task kept')

sys.exit(1 if FAILED else 0)
