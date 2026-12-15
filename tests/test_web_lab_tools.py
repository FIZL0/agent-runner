"""F804a1: the lab's Tools page gets made-up tools, and its presses answer as a run's /tools would (run in node)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'
bad = 0


def check(got, want, what):
    global bad
    if got != want:
        bad += 1
        print(f'FAIL {what}: {got!r} != {want!r}')
    else:
        print(f'ok   {what}')


def logic_js(cases):
    js = (PAGE / '064-lab-tools.logic.js').read_text(encoding='utf-8')
    js += ("\nconst cases=JSON.parse(require('fs').readFileSync(0,'utf8'));const terms={};"
           "process.stdout.write(JSON.stringify(cases.map(([fn,...a])=>fn==='labTerm'?labTerm(terms,a[0]):eval(fn)(...a))));\n")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'lab.js').write_text(js, encoding='utf-8')
        r = subprocess.run(['node', str(Path(d) / 'lab.js')], input=json.dumps(cases), capture_output=True, text=True,
                           timeout=60)
    check(r.returncode, 0, 'node runs the lab tools script ' + r.stderr[-400:])
    return json.loads(r.stdout or 'null') or [None] * len(cases)


now = 1_800_000_000
got = logic_js([['labToolsParse', 'junk'], ['labToolsParse', '{"devices":[],"toml":[],"logins":[]}']])
ex, empty = got
check(sorted(ex), ['devices', 'logins', 'toml'], 'bad text gives the examples')
check(empty['devices'], [], 'kept tools are read back')
tools, saved, noname, press, ask, test, secret, term = logic_js([
    ['labTools', ex, now, 0],
    ['labToolDone', ex, {'op': 'save', 'kind': 'ssh', 'name': 'box', 'host': 'box.example'}, now],
    ['labToolDone', ex, {'op': 'save', 'kind': 'ssh', 'name': 'macmini', 'host': 'x'}, now],
    ['labToolDone', ex, {'op': 'press', 'name': 'macmini', 'source': 'device', 'button': 'Disk space'}, now],
    ['labToolDone', ex, {'op': 'press', 'name': 'macmini', 'source': 'device', 'button': 'Restart'}, now],
    ['labToolDone', ex, {'op': 'test', 'name': 'oldpi', 'source': 'device'}, now],
    ['labToolDone', ex, {'op': 'secret', 'name': 'oldpi', 'source': 'device', 'what': 'password', 'password': 'pw'}, now],
    ['labTerm', {'op': 'term_open'}],
])
check(tools['ok'] and tools['lab'], True, 'the answer is the lab\'s')
check(len(tools['tools']), 5, 'five example tools')
check({t['source'] for t in tools['tools']}, {'device', 'runner.toml'}, 'devices and runner.toml tools')
check([t['name'] for t in saved['kept']['devices']][-1], 'box', 'a saved device is kept')
check(noname['answer']['ok'], False, 'a taken name is refused')
check(press['answer']['lines'][0], '$ ssh macmini.example df -h', 'a press shows its command')
check(ask['answer'].get('ask'), 'Restart the Mac? A build on it stops.', 'a press with a question asks it')
check('hostkey' in test['answer'], True, 'a first test shows the fingerprint')
check('pw' in json.dumps(secret), False, 'a typed secret is kept nowhere')
check(term['id'], 'lab1', 'the example terminal opens')
sys.exit(1 if bad else 0)
