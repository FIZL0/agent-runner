"""B1207: a merge waits for its after: tasks' work to be on the branch."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import merge_after as MA  # noqa: E402

bad = 0


def check(ok, what):
    global bad
    print(('ok   ' if ok else 'FAIL ') + what)
    bad += not ok


main = {'A1'}
check(MA.hold('B', 'main', after=('A1',), on_main=lambda d, b: d in main) == '', 'dependency on main: merges')
why = MA.hold('B', 'main', after=('A2',), on_main=lambda d, b: d in main, has_branch=lambda d: False)
check('A2' in why and why.startswith('held'), 'ticked but unmerged, no branch: left alone with a reason')
check(MA.hold('B', 'main', after=('A2',), on_main=lambda d, b: False, landed={'A2'}) == '', 'landed in this run: merges')
waits = []


def sleep(s):
    waits.append(s)
    main.add('A3')


check(MA.hold('B', 'main', after=('A3',), on_main=lambda d, b: d in main, has_branch=lambda d: True, sleep=sleep) == ''
      and len(waits) == 1, 'dependency branch still merging: waits, then merges')
t = [0]
why = MA.hold('B', 'main', after=('A4',), on_main=lambda d, b: False, has_branch=lambda d: True, limit=5,
              sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0])
check('A4' in why, 'a wait that runs out leaves it alone')
src = (Path(__file__).resolve().parent.parent / 'agent_runner/merge.py').read_text()
check('merge_after.hold(' in src, 'merge_tries checks after: dependencies')
sys.exit(1 if bad else 0)
