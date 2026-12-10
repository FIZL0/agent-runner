"""F726: projects on other machines, the hosts command and status's 'Projects elsewhere' line."""
from __future__ import annotations

import contextlib
import io

from _check import FAILED, check, eq

from agent_runner import guide, project_hosts as H, status

check(H.line() == '' and status._hosts_line() == '', 'none recorded: no line')
with contextlib.redirect_stdout(io.StringIO()):
    eq(H.main(['add', 'iFizBox', '--machine', 'ryha', '--ssh', 'omarchy-desktop']), 0, 'add works')
eq(status._hosts_line(), 'Projects elsewhere: iFizBox on ryha (ssh omarchy-desktop)',
   'status names iFizBox, its machine and its ssh host')
with contextlib.redirect_stderr(io.StringIO()):
    eq(H.main(['add', 'X']), 2, 'add without a machine is refused')
    eq(H.main(['add', 'X', '--nope', '1']), 2, 'an unknown option is refused')
check(H.main(['remove', 'iFizBox']) == 0 and H.line() == '', 'remove takes it off')
text = guide.CONTROL.format(cmd='agent-runner', repo='demo', needs='Needs you', watch='', answer='', log='run.log')
check('Projects elsewhere:' in text and 'agent-runner hosts add' in text,
      'the control brief says to check Projects elsewhere before searching')

raise SystemExit(1 if FAILED else print('\nall checks passed'))
