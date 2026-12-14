"""F777: the control brief and the task brief tell a session to look a name up (ACCESS.md, ssh config, hosts) and
try it before saying it cannot reach a host or project."""
from __future__ import annotations

import sys

from _check import FAILED, check, has

from agent_runner import brief, guide
from agent_runner.guide_text import LOOKUP_NAMES

print('F777: the lookup rule')
has(LOOKUP_NAMES, r'ACCESS\.md', 'names ACCESS.md')
has(LOOKUP_NAMES, r'~/\.ssh/config', 'names the ssh config')
has(LOOKUP_NAMES, r'Include', 'names its Includes')
has(LOOKUP_NAMES, r'agent-runner hosts', 'names hosts')
has(LOOKUP_NAMES, r'ssh NAME', 'tries ssh before asking')
has(LOOKUP_NAMES, r'file it there with `plan add`', 'files to another project where its runner lives')
control = guide.CONTROL.format(cmd='agent-runner', repo='demo', needs='Needs you', watch='', answer='', log='run.log')
check(LOOKUP_NAMES in control, 'the control brief carries the rule')
check(LOOKUP_NAMES in brief.PROMPT, 'the task brief carries the rule')
sys.exit(1 if FAILED else 0)
