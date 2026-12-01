"""F606c: /goal <text> in a chat starts a goal; the control session offers a DECIDE on goal-shaped asks."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import goal  # noqa: E402
from agent_runner.chat_commands import start_goal  # noqa: E402
from agent_runner.guide_control import goal_offer  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    rd = Path(d)
    g = start_goal('/goal make the app work like Notes', rd)
    assert g and g['text'] == 'make the app work like Notes' and g['id'] == 'G1', g
    assert [x['id'] for x in goal.load(rd)] == ['G1']
    assert start_goal('/goal', rd) is None
    assert start_goal('hello there', rd) is None
    assert len(goal.load(rd)) == 1

line = goal_offer('I want this to be like Notes')
assert line.startswith('DECIDE:') and 'Make it a goal' in line, line
assert goal_offer('fix the typo in the header') == ''
print('ok')
