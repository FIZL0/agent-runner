"""Goal mode's data and words (agent_runner/goal.py)."""
import sys
import tempfile
from pathlib import Path

from _check import FAILED, check, eq

from agent_runner import goal

eq(goal.review_flag('--review show Make it like Notion'), ('show', 'Make it like Notion'), 'F676: the flag passes it')
eq(goal.review_flag('Make it like Notion, show me before merging'), (None, 'Make it like Notion, show me before merging'),
   'F676: the wording is not read: project setting')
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
    g = goal.new_goal(Path(d), '--review show I want this to be like Things 3', now=1.0)
    eq(g['id'], 'G1', 'first id')
    eq(g['review'], 'show', 'review from the flag')
    eq([s['kind'] for s in g['steps']], ['R', 'R', 'T', 'R'], 'parity steps')
    check('spec' in g['steps'][1]['text'] and 'side-by-side' in g['steps'][2]['text'], 'steps words')
    g2 = goal.new_goal(Path(d), 'Ship the iOS app', review='merge')
    eq((g2['id'], g2['steps'], g2['review']), ('G2', [], 'merge'), 'plain goal')
    goal.mark(Path(d), 'G1', task='R1')
    goal.mark(Path(d), 'G2', state='met')
    eq([x['id'] for x in goal.open_goals(Path(d))], ['G1'], 'open goals')
    eq(goal.load(Path(d))[0]['tasks'], ['R1'], 'task kept')

with tempfile.TemporaryDirectory() as d:  # F622: pause, resume, delete
    p = Path(d)
    goal.new_goal(p, 'Ship it')
    goal.mark(p, 'G1', task='F1')
    goal.mark(p, 'G1', task='F2')
    goal.mark(p, 'G1', task='F3')
    eq(goal.pause(p, 'G1')['state'], 'paused', 'paused')
    eq(goal.open_goals(p), [], 'a paused goal files no tasks (the loop ticks open goals)')
    eq([g['id'] for g in goal.listed_goals(p)], ['G1'], 'still listed')
    eq(goal.paused_task_ids(p), {'F1', 'F2', 'F3'}, 'its tasks held')
    from types import SimpleNamespace
    from agent_runner import sched
    old_c, sched.C = sched.C, SimpleNamespace(notes=lambda: p)
    try:
        eq(sched.goal_paused(), {'F1', 'F2', 'F3'}, 'the run holds a paused goal\'s tasks (Held.holding)')
    finally:
        sched.C = old_c
    eq(goal.resume(p, 'G1')['state'], 'open', 'resumed')
    eq(goal.paused_task_ids(p), set(), 'nothing held')
    eq(goal.pause(p, 'G9'), None, 'no such goal')
    dropped = []
    r = goal.delete(p, 'G1', {'F1', 'F2'}, lambda t: t == 'F2', dropped.append)
    eq(r, (['F1'], ['F2', 'F3']), 'not started dropped; running F2 and merged F3 stay')
    eq(dropped, ['F1'], 'drop called')
    eq(goal.load(p), [], 'goal removed')
    eq(goal.delete(p, 'G1', set(), bool, dropped.append), None, 'gone')

sys.exit(1 if FAILED else 0)
