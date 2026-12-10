"""F725: the Tools page's Machines list names each SSH device's ssh host."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import web_tools as W  # noqa: E402

bad = 0


def ok(cond, what):
    global bad
    print(('ok   ' if cond else 'FAIL ') + what)
    bad += not cond


tools = [{'source': 'device', 'kind': 'ssh', 'name': 'ryha', 'label': 'ryha', 'alias': 'omarchy-desktop'},
         {'source': 'device', 'kind': 'ssh', 'name': 'mini', 'host': 'mini.local', 'user': 'me', 'port': 2222},
         {'source': 'device', 'kind': 'other', 'name': 'rig', 'reach': 'tcp:x:1'},
         {'source': 'runner.toml', 'name': 'iphone15'}]
ms = W.machines(tools)
ok(ms[0]['here'] and ms[0]['name'], 'this machine first, named')
ok({'name': 'ryha', 'ssh': 'omarchy-desktop', 'here': False} in ms, 'ryha as omarchy-desktop')
ok(any(m['ssh'] == 'me@mini.local -p 2222' for m in ms), 'own host with user and port')
ok(len(ms) == 3, 'other kinds and runner.toml tools are not machines')
ok('ryha as ssh omarchy-desktop' in W.line(ms), 'line names the ssh host')
js = (Path(__file__).resolve().parent.parent / 'agent_runner/page/130-tools.js').read_text()
ok('machinesHTML(d.machines)' in js, 'page draws the Machines card')
sys.exit(1 if bad else 0)
