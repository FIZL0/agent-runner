"""F843: the overview's Use spare limit switch: saved in the device file, a project's own value shown."""
import os, sys, tempfile
import _tmproot  # noqa: F401  T300: its temp folders are removed at exit
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import spare_all

d = Path(tempfile.mkdtemp())
os.environ['XDG_CONFIG_HOME'] = str(d / 'cfg')
proj = d / 'p'; proj.mkdir()
(d / 'q').mkdir()
bad = 0
def check(name, ok):
    global bad
    print(('ok  ' if ok else 'FAIL'), name); bad += not ok
check('default off', spare_all.device_choice() == 'off')
spare_all.set_device('now')
check('now written', 'spare_limit = "now"' in (d / 'cfg/agent-runner/runner.toml').read_text())
(proj / 'runner.local.toml').write_text('[run]\nspare_limit = false\n')
s = spare_all.state({'p': proj, 'q': d / 'q'})
check('state', s == {'device': 'now', 'overrides': {'p': 'off'}})
spare_all.set_device('near')
check('near true', 'spare_limit = true' in (d / 'cfg/agent-runner/runner.toml').read_text())
try:
    spare_all.set_device('x'); check('bad refused', False)
except ValueError:
    check('bad refused', True)
sys.exit(1 if bad else 0)
