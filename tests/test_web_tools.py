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
# F771: Launch commands
trees = [('/r/main', 'main'), ('/w/s1', 'task/F1'), ('/w/fix', ''), ('/w/my dir', 'wip/x')]
ls = W.launches('/r/main', trees)
cmds = [x['cmd'] for x in ls]
ok(cmds[0] == 'agent-runner' and 'upgrade' in cmds[1], 'released and upgraded versions first')
ok('/r/main/run' in cmds and '/w/s1/run' in cmds and "'/w/my dir/run'" in cmds, 'main checkout and task worktrees, quoted')
ok('/w/fix/run' not in cmds, 'a detached worktree is no launch')
ok(any(x['label'].endswith('task/F1') for x in ls), 'a worktree is named by its branch')
ok(len([c for c in W.launches('/r/main', [('/r/main', 'main')] + [(f'/w/{i}', f'task/X{i}') for i in range(20)])
        if c['cmd'].startswith('/w/')]) == 8, 'at most 8 worktrees')
real = W.launches()
ok(any(x['cmd'].endswith("/run") for x in real), 'this repo: a ./run launch')
ok(__import__('os').access(Path(__file__).resolve().parent.parent / 'run', __import__('os').X_OK), './run is executable')
part = (Path(__file__).resolve().parent.parent / 'agent_runner/page/131-tools-links.js').read_text()
ok('launchHTML()' in part and 'data-plinkcopy="l${i}"' in part and '>Launch<' in part, 'page draws Launch with Copy')
sys.exit(1 if bad else 0)
