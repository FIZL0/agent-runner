"""B972: state.log with no project config loaded prints and does not raise."""
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent_runner import state  # noqa: E402

saved = state.C
state.C = None
try:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        state.log('hello outside a project')
        state.log('an event', kind='x', tid='B1')
    assert 'hello outside a project' in out.getvalue(), out.getvalue()
    assert 'an event' in out.getvalue()
finally:
    state.C = saved
print('ok')
