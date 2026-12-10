"""F732: lanes wired in: the scheduler's queues by lane, merge's lane target, `plan add --lane`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import lanes, merge as M, plan as P, sched as S  # noqa: E402

fails = 0


def eq(got, want, what):
    global fails
    ok = got == want
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else f'\n         got {got!r}\n         want {want!r}'))
    fails += not ok


PLAN = ['# Plan', '', '## Now', '',
        '- [ ] **F1** main work | files: a.py',
        '- [ ] **F2** beta work | files: b.py | lane: beta',
        '- [x] **F3** done beta | lane: beta',
        '- [ ] **B5** gamma | lane: gamma']
S.plan_text = M.plan_text = lambda branch: PLAN

eq(S.off_lane('main'), {'F2': 'beta', 'B5': 'gamma'}, 'a run on main holds every lane task')
eq(S.off_lane('lane/beta'), {'F1': '', 'B5': 'gamma'}, 'a run on a lane picks only that lane')
h = S.Held([], [], set(), set(), set(), {}, set(), off_lane={'F2': 'beta'})
eq(S.holds(('F2', '', set(), set()), set(), h), ('lane', None), 'holds names the lane')

made = []
lanes.names = lambda root: ['beta']
lanes.create = lambda root, name, start: made.append((name, start)) or 'lane/' + name
eq(M.lane_target('F2', 'main'), 'lane/beta', 'a lane task lands on its lane')
eq(M.lane_target('F1', 'main'), 'main', 'a main task lands on main')
eq((M.lane_target('B5', 'main'), made), ('lane/gamma', [('gamma', 'main')]), 'a missing lane is made from main first')

eq(P.lane_flag(['x', '--lane', 'beta', '--files', 'a']), (['x', '--files', 'a'], 'beta'), '--lane NAME is read')
eq(P.lane_flag(['x', '--lane=beta']), (['x'], 'beta'), '--lane=NAME is read')
eq(P.lane_flag(['x']), (['x'], None), 'no --lane')
eq(P.lane_flag(['x', '--lane', 'Bad']), (['x'], ''), 'a bad lane name is refused')

sys.exit(1 if fails else 0)
