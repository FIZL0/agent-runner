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
# F759: a device not used here is one row until its name is pressed; a used one keeps its whole card
import shutil, subprocess  # noqa: E402
if shutil.which('node'):
    drv = r'''
const src = require('fs').readFileSync(process.argv[1], 'utf8'), cut = (a, b) => src.slice(src.indexOf(a), src.indexOf(b, src.indexOf(a)));
const S = {toolBusy: '', toolSaid: {}, tools: {secure: true, tools: []}, sure: null};
const esc = s => String(s ?? '');
const f = new Function('S', 'esc', 'card', 'render', cut('const toolSaid=', 'function toolHostKey') + cut('function toolHostKey', 'function toolsHTML')
  + cut('async function toolClick', '\n}\n') + '\n}; return {toolCard, toolClick}')(S, esc, (h, c, a) => h, () => {});
const t = used => ({name: 'tp', label: 'tp', source: 'device', kind: 'ssh', host: 'h', port: 22, used, description: 'LONGNOTE', secrets: {}});
const out = {used: f.toolCard(t(true)), shut: f.toolCard(t(false))};
f.toolClick({dataset: {tool: 'fold', name: 'tp'}}).then(() => { out.open = f.toolCard(t(false)); console.log(JSON.stringify(out)) });
'''
    import json  # noqa: E402
    o = json.loads(subprocess.run(['node', '-e', drv, str(Path(__file__).resolve().parent.parent / 'agent_runner/page/130-tools.js')],
                                  capture_output=True, text=True, timeout=60).stdout)
    ok('LONGNOTE' in o['used'] and 'Test connection' in o['used'], 'used device: whole card')
    ok('LONGNOTE' not in o['shut'] and 'not used here' in o['shut'] and 'data-tooluse' in o['shut'] and 'Test connection' not in o['shut'], 'unused device: one row')
    ok('LONGNOTE' in o['open'] and 'Test connection' in o['open'], 'unused device pressed: whole card')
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
