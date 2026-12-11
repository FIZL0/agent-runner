"""B1090: an idle-closed chat whose last reply asks the person something keeps needs_reply (not Quiet)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import control, control_misc, ui_model  # noqa: E402
from agent_runner import ui_model_snapshot as M  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


control_misc.idle_closed_chats = lambda quiet, now=None: {1: (1000.0, 'sid-ask'), 2: (1000.0, 'sid-plain')}
control.control_given = lambda n: ''
ui_model.chat_quiet = lambda: 21600.0
ui_model.chat_row = lambda n, sid: {'last': 'claude', 'at': 1000, 'needs_reply': sid == 'sid-ask',
                                     **({'question': 'DECIDE: Ship it? [Yes / No]'} if sid == 'sid-ask' else {})}
rows = {r['name']: r for r in M.closed_rows()}
check('idle-closed chat ending on a DECIDE is not quiet', rows['c1']['needs_reply'] is True)
check('idle-closed chat with no question is quiet', rows['c2']['needs_reply'] is False)
check('both are closed rows', rows['c1']['closed'] and rows['c2']['closed'])
sys.exit(1 if fails else 0)
