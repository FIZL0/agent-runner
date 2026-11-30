"""F555: with a [run] project, the run page's name and control session names carry it."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import control as K, state  # noqa: E402
from agent_runner.control_settled import title_id  # noqa: E402

old = state.C
fails = 0


def check(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(('ok  ' if ok else 'FAIL'), name, repr(got), '' if ok else f'want {want!r}')


try:
    repo = state.ROOT.name
    state.C = SimpleNamespace(project='')
    check('no project: repo name', K.run_label(), repo)
    check('no project: control name', K.control_base_name(3), f'{repo} · 3')
    state.C = SimpleNamespace(project='web')
    check('project: label', K.run_label(), f'{repo} · web')
    check('project: control name', K.control_name(2), f'{repo} · web · control 2')
    check('project: summary name', K.control_summary_name(4, 'F12 fix it'), f'{repo} · web · F12 · fix it')
    check('project: title id', title_id(K.control_summary_name(4, 'F12 fix it'), K.run_label()), 'F12')
finally:
    state.C = old
sys.exit(1 if fails else 0)
