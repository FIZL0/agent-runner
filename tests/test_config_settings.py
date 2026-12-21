"""B1188: `agent-runner settings` lists the [app_user] block, its keys and defaults."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner.config import settings_reference
from agent_runner import app_user

out = settings_reference()
bad = []
if '[app_user]' not in out:
    bad.append('no [app_user] block')
for k in ('start', 'input', 'shot', 'stop', 'off_limits', 'every', 'tokens'):
    if f'# {k} = ' not in out:
        bad.append(f'no {k} key')
if f'every = {app_user.EVERY}' not in out:
    bad.append('every default missing')
print('\n'.join(bad) or 'ok')
sys.exit(1 if bad else 0)
