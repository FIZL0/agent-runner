"""B1110: the task prompt holds the plain-shell rule (pass it on to subagents) and the fence denies rm/mv on a $VAR path."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner.guide_text import SAFE_SHELL  # noqa: E402
from agent_runner.tools import fence  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


def bash(cmd):
    return fence('Bash', {'command': cmd}, '/tmp', '/tmp/wt', '/tmp/root', '/tmp/slots', '/tmp/root/.runner', False)


check('rule: no shell variables', 'no shell variables' in SAFE_SHELL)
check('rule: subagent prompts', 'subagent' in SAFE_SHELL)
why = bash('rm -f $S/x')
check('deny rm -f $S/x', bool(why) and 'literal absolute path' in why)
check('deny mv ${A} /tmp/y', bool(bash('mv ${A} /tmp/y')))
check('deny rm in a chain', bool(bash('cd /tmp && rm -rf "$D"')))
check('allow rm -f /tmp/x', bash('rm -f /tmp/x') is None)
check('allow echo $S', bash('echo $S') is None)
check('allow mv in quotes text', bash("git commit -m 'rm $x'") is None)
sys.exit(1 if fails else 0)
