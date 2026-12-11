"""F732: lanes wired in: the scheduler's queues by lane, merge's lane target, `plan add --lane`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import branch_queue as lanes, plan as P, sched as S, state  # noqa: E402

fails = 0


def eq(got, want, what):
    global fails
    ok = got == want
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else f'\n         got {got!r}\n         want {want!r}'))
    fails += not ok


PLAN = ['# Plan', '', '## Now', '',
        '- [ ] **F1** main work | files: a.py',
        '- [ ] **F2** beta work | files: b.py | branch: lane/beta',
        '- [x] **F3** done beta | lane: beta',
        '- [ ] **B5** gamma | lane: gamma']
S.plan_text = state.plan_text = lambda branch: PLAN

eq(S.off_lane('main'), {'F2': 'beta', 'B5': 'gamma'}, 'a run on main holds every lane task')
eq(S.off_lane('lane/beta'), {'F1': '', 'B5': 'gamma'}, 'a run on a lane picks only that lane')
h = S.Held([], [], set(), set(), set(), {}, set(), off_lane={'F2': 'beta'})
eq(S.holds(('F2', '', set(), set()), set(), h), ('lane', None), 'holds names the lane')

made = []
lanes.names = lambda root: ['beta']
lanes.create = lambda root, name, start: made.append((name, start)) or 'lane/' + name
eq(lanes.landing('F2', 'main'), 'lane/beta', 'a lane task lands on its lane')
eq(lanes.landing('F1', 'main'), 'main', 'a main task lands on main')
eq((lanes.landing('B5', 'main'), made), ('lane/gamma', [('gamma', 'main')]), 'a missing lane is made from main first')

eq(P.lane_flag(['x', '--lane', 'beta', '--files', 'a']), (['x', '--files', 'a'], 'beta'), '--lane NAME is read')
eq(P.lane_flag(['x', '--lane=beta']), (['x'], 'beta'), '--lane=NAME is read')
eq(P.lane_flag(['x']), (['x'], None), 'no --lane')
eq(P.lane_flag(['x', '--branch', 'lane/beta']), (['x'], 'beta'), '--branch lane/NAME is read')
eq(P.lane_flag(['x', '--branch=beta']), (['x'], 'beta'), '--branch=NAME is read')
eq(P.lane_flag(['x', '--lane', 'Bad']), (['x'], ''), 'a bad lane name is refused')

# landed on a lane branch: blocked on the main plan, naming the branch; ticked once that branch merges into main
import subprocess as sp  # noqa: E402
import tempfile  # noqa: E402
from agent_runner import gitops  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    g = lambda *a: sp.run(['git', *a], cwd=root, capture_output=True, text=True)  # noqa: E731
    g('init', '-q', '-b', 'main')
    g('config', 'user.email', 't@t'), g('config', 'user.name', 't')
    (root / 'plan').mkdir()
    todo = root / 'plan' / 'TODO.md'
    todo.write_text('# Plan\n\n## Now\n\n- [ ] **F2** beta work | files: b.py | lane: beta\n', encoding='utf-8')
    (root / 'plan' / 'DONE.md').write_text('# Done\n', encoding='utf-8')
    g('add', '-A'), g('commit', '-qm', 'init'), g('branch', 'lane/beta')
    state.ROOT = root
    state.plan_rel = lambda name: 'plan/' + name
    state.commit_plan = lambda msg, *rels: not g('commit', '-qam', msg).returncode
    state.git = lambda *a, cwd=None, **kw: gitops.git(*a, cwd=cwd or root, **kw)
    state.plan_text = lambda branch: todo.read_text(encoding='utf-8').splitlines()
    eq(lanes.landed('F2', 'main', None), None, 'a landing on main changes nothing here')
    eq('[ ] **F2**' in todo.read_text(encoding='utf-8'), True, 'still open')
    eq(lanes.landed('F2', 'lane/beta', 'conflict'), 'conflict', 'a failed landing changes nothing')
    lanes.landed('F2', 'lane/beta', None)
    text = todo.read_text(encoding='utf-8')
    eq(('[~] **F2**' in text, 'landed on branch lane/beta, waits for that branch to merge' in text), (True, True),
       'landed on a lane: blocked on the main plan, naming the branch')
    eq(lanes.waiting(text.splitlines()), {'F2': 'lane/beta'}, 'waiting reads it back')
    g('checkout', '-q', 'lane/beta')
    (root / 'b.py').write_text('x = 1\n', encoding='utf-8')
    g('add', 'b.py'), g('commit', '-qm', 'beta work'), g('checkout', '-q', 'main')
    eq(lanes.settle('main'), [], 'the lane branch not merged yet: nothing ticked')
    g('merge', '-q', '--no-edit', 'lane/beta')
    eq(lanes.settle('main'), ['F2'], 'merged into main: ticked')
    eq('**F2**' in todo.read_text(encoding='utf-8'), False, 'off the open list')

    # F731e: the same branch in a linked repo is asked to land there too
    from agent_runner import land  # noqa: E402
    other = root / 'other'
    other.mkdir()
    o = lambda *a: sp.run(['git', *a], cwd=other, capture_output=True, text=True)  # noqa: E731
    o('init', '-q', '-b', 'main'), o('config', 'user.email', 't@t'), o('config', 'user.name', 't')
    (other / 'a').write_text('a\n'), o('add', 'a'), o('commit', '-qm', 'a'), o('checkout', '-qb', 'lane/beta')
    (other / 'b').write_text('b\n'), o('add', 'b'), o('commit', '-qm', 'b'), o('checkout', '-q', 'main')
    got = land.land_linked('lane/beta', [str(other), str(root / 'none')], todo)
    text = todo.read_text(encoding='utf-8')
    eq((len(got), 'land branch lane/beta in other too' in text, '[~]' in text and 'CONFIRM: merge branch lane/beta' in text),
       (1, True, True), 'the linked repo is asked, blocked on a person; a folder with no such branch is not')
    eq(land.land_linked('lane/beta', [str(other)], todo), [], 'asked once')
    o('merge', '-q', '--no-edit', 'lane/beta')
    eq(land.land_linked('lane/beta', [str(other)], root / 'plan' / 'TODO.md'), [], 'landed there already: nothing')

# B1106: a lane branch made before a task was added to the main plan: picking on lane/NAME still sees it
MAIN = ['# Plan', '', '## Now', '', '- [ ] **F2** beta work | lane: beta', '- [ ] **F9** later beta | lane: beta']
OLD = ['# Plan', '', '## Now', '', '- [ ] **F2** beta work | lane: beta']
state.plan_text = lambda branch: MAIN if branch == 'main' else OLD
state.default_branch = lambda: 'main'
S.plan_text = getattr(S, 'lane_plan_text', lambda branch: state.plan_text(branch))  # before B1106: the branch's own plan
eq('F9' in S.open_tasks('lane/beta'), True, 'a task added to the main plan after the lane branch was made is picked there')
eq(S.off_lane('lane/beta'), {}, 'its queue is the main plan\'s lane tasks')

sys.exit(1 if fails else 0)
