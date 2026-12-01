"""Goal mode in the loop (agent_runner/goal_loop.py): a goal agent queues steps, its check, marks the goal met, and
holds merges of a goal whose review setting is 'show'."""
import sys
import tempfile
from pathlib import Path

from _check import FAILED, check, eq

from agent_runner import goal, goal_loop as GL

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    todo, done = d / 'TODO.md', d / 'DONE.md'
    todo.write_text('# TODO\n\n### Next\n\n')
    done.write_text('# DONE\n\n')
    n = [0]

    def add(kind, text):
        n[0] += 1
        tid = f'{kind}{n[0]}'
        todo.write_text(todo.read_text() + f'- [ ] **{tid}** {text}\n')
        return tid

    def tick_off(tid):
        todo.write_text(todo.read_text().replace(f'- [ ] **{tid}**', f'- [x] **{tid}**'))

    g = goal.new_goal(d, 'I want this to be like Things 3, show me first')
    said = GL.tick(d, str(todo), str(done), add=add, log=lambda s: None)
    eq(said, ['goal G1: queued R1, queued R2, queued T3, queued R4'], 'parity steps queued')
    check('Goal G1: Goal parity' in todo.read_text(), 'tasks name their goal')
    eq(GL.tick(d, str(todo), str(done), add=add, log=lambda s: None), [], 'nothing twice')
    # a session files a step toward the goal: adopted
    add('F', 'Goal G1: the list screen')
    GL.tick(d, str(todo), str(done), add=add, log=lambda s: None)
    check('F5' in goal.load(d)[0]['tasks'], 'filed step adopted')
    # review 'show' holds the merge until OKed
    check(GL.holds_merge(d, 'F5', 'merge', ('F5', 2, 'sid')), 'show holds')
    eq(GL.held_ids(d), ['F5'], 'held kept')
    eq(GL.approved_merges(d), [], 'not OKed yet')
    eq([r['task'] for r in GL.held_rows(d)], ['F5'], 'held row for the run page')
    cards = GL.held_cards(d)
    eq((cards[0]['id'], cards[0]['answers']), ('F5', ['Merge', 'Not yet']), 'Needs you card')
    eq(GL.answer_held(d, 'F5', 'Not yet'), 'F5 stays held until you say Merge', 'not yet keeps it')
    eq(GL.approved_merges(d), [], 'still held')
    eq(GL.answer_held(d, 'X9', 'Merge'), 'X9 is not held for a goal', 'not held')
    check(GL.answer_held(d, 'F5', 'Merge').startswith('F5 merges'), 'Merge OKs')
    eq(GL.held_rows(d), [], 'OKed is no longer a card')
    check(GL.approve(d, 'F5'), 'approve')
    eq(GL.approved_merges(d), [('F5', 2, 'sid')], 'OKed merges')
    eq(GL.held_ids(d), [], 'held taken off')
    check(not GL.holds_merge(d, 'F5', 'merge'), 'approved passes')
    check(not GL.holds_merge(d, 'X9', 'merge'), 'not a goal task')
    for t in ('R1', 'R2', 'T3', 'R4', 'F5'):
        tick_off(t)
    eq(GL.tick(d, str(todo), str(done), add=add, log=lambda s: None), ['goal G1: queued R6'], 'device check')
    check('check on the devices' in todo.read_text(), 'check words')
    eq(goal.load(d)[0]['state'], 'open', 'open while checking')
    add('F', 'Goal G1: the settings screen is missing')  # the check filed what is missing
    tick_off('R6')
    GL.tick(d, str(todo), str(done), add=add, log=lambda s: None)
    tick_off('F7')
    eq(GL.tick(d, str(todo), str(done), add=add, log=lambda s: None), ['goal G1: queued R8'], 'checks again')
    tick_off('R8')
    eq(GL.tick(d, str(todo), str(done), add=add, log=lambda s: None), ['goal G1: met'], 'met')
    eq(goal.load(d)[0]['state'], 'met', 'goal met')
    # a plain goal follows the project's merge setting and starts from a planning step
    goal.new_goal(d, 'Make the app faster')
    eq(GL.tick(d, str(todo), str(done), add=add, log=lambda s: None), ['goal G2: queued R9'], 'planning step')
    check(not GL.holds_merge(d, 'R9', 'merge'), 'project setting merges')

sys.exit(1 if FAILED else 0)
