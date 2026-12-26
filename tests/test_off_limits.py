"""F854: off-limits devices: the hook refuses ssh, scp and rsync to them, briefs name them, Home toggles them."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from pathlib import Path

from _check import FAILED, check, eq  # noqa: F401  (sets sys.path)

TMP = Path(tempfile.mkdtemp(prefix='ar-offlimits-'))
# B1249: node may be a version manager's shim (mise) that reads its config under the real HOME: run it with that
REAL_ENV = dict(os.environ)
os.environ['XDG_CONFIG_HOME'] = str(TMP / 'cfg')
os.environ['HOME'] = str(TMP / 'home')
(TMP / 'home' / '.ssh').mkdir(parents=True)
(TMP / 'home' / '.ssh' / 'config').write_text('Host mba macbook\n  HostName mba.tail1.ts.net\n  User me\nHost tp\n  HostName 10.0.0.5\n')

from agent_runner import off_limits as O  # noqa: E402

TAIL = [{'mba', 'mba.tail1.ts.net', '100.64.0.7'}, {'tp', '100.64.0.9'}]


def test_aliases():
    reach = O.aliases(['mba'], tail=TAIL)
    for n in ('mba', 'macbook', 'mba.tail1.ts.net', '100.64.0.7'):
        check(n in reach, f'{n} reaches mba')
    check('tp' not in reach and '100.64.0.9' not in reach, 'another device is not off limits')


def test_refuse():
    reach = O.aliases(['mba'], tail=TAIL)
    for cmd in ('ssh mba echo hi', 'ssh -p 22 me@macbook "open x.app"', 'scp build.zip mba:/tmp/', 'cd x && rsync -a d/ me@100.64.0.7:/d',
                '/usr/bin/ssh mba.tail1.ts.net', 'h=mba; ssh $h ls', './run device ssh mba -- ls', 'run device copy a mba:/b', 'tailscale ssh mba'):
        check(O.refuse(cmd, reach), f'refused: {cmd}')
    for cmd in ('ssh tp ls', 'echo mba', 'git log', 'scp a tp:/b', './run device ssh t490 -- ls'):
        check(not O.refuse(cmd, reach), f'allowed: {cmd}')
    check(not O.refuse('ssh mba', set()), 'nothing off limits: nothing refused')


def test_settings_and_brief():
    eq(O.device_names(), [], 'nothing set at first')
    O.set_device('mba', True)
    O.set_device('tp', True)
    eq(O.device_names(), ['mba', 'tp'], 'both set in the device file')
    O.set_device('TP', False)
    eq(O.device_names(), ['mba'], 'unset again, any case')
    check('mba' in O.names(TMP), 'names() has the device file\'s')
    line = O.brief_line(['mba'])
    check('mba' in line and 'never ssh' in line and 'Needs you' in line, 'the brief line', line)
    eq(O.brief_line([]), '', 'no line when none')
    try:
        O.set_device('a b; rm', True)
        check(False, 'a bad name is refused')
    except ValueError:
        pass


def test_guard_and_hook():
    O._TAIL[:] = [1e18, TAIL]  # no tailscale call in the test
    check(O.guard('Bash', {'command': 'ssh macbook ls'}, str(TMP)), 'the guard refuses by alias')
    check(not O.guard('Edit', {'command': 'ssh mba'}, str(TMP)), 'only Bash is looked at')
    stdin, out = sys.stdin, io.StringIO()
    sys.stdin = io.StringIO(json.dumps({'tool_name': 'Bash', 'tool_input': {'command': 'scp x mba:/y'}}))
    real, sys.stdout = sys.stdout, out
    try:
        O.hook_main([str(TMP)])
    finally:
        sys.stdin, sys.stdout = stdin, real
    check('"deny"' in out.getvalue(), 'the hook denies', out.getvalue())
    check(O.blocked('mba', {'host': 'mba.tail1.ts.net'}, TMP), 'run device ssh refuses it')
    check(not O.blocked('t490', {'host': 'tp'}, TMP), 'run device ssh allows another')


def test_control_settings():
    src = (Path(__file__).resolve().parents[1] / 'agent_runner' / 'control.py').read_text()
    fence = (Path(__file__).resolve().parents[1] / 'agent_runner' / 'off_limits.py').read_text()
    check("'fence-devices'" in fence and "'PreToolUse': off_limits.pre_tool_use" in src, 'control sessions get the guard hook')


def test_home_toggle():
    """Runner Home's Devices tab: a switch per machine, on for one off limits; a tap posts here and to each peer."""
    import shutil
    import subprocess
    if not shutil.which('node'):
        print('  skip: no node for the page check')
        return
    js = (Path(__file__).resolve().parents[1] / 'agent_runner' / 'page' / '050-home.js').read_text()
    part = js[js.index('const offOn='):js.index('/* --- F687')]
    prog = ('const H={offLimits:["MBA"],devices:[{host:"mba",id:"p1"},{host:"desk",here:true,id:"local"}]};const posts=[];'
            'const esc=s=>String(s),card=h=>h,render=()=>{},toast=()=>{};'
            'const homePost=(p,b)=>{posts.push(p);return Promise.resolve({ok:true})};' + part +
            ';const h=offLimitsHTML(H.devices);offLimitsSet("desk",true);'
            'console.log(JSON.stringify({h,posts,off:H.offLimits}))')
    r = subprocess.run(['node', '-e', prog], capture_output=True, text=True, timeout=60, env=REAL_ENV)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        check(False, 'the page part runs', r.stderr[-500:])
        return
    eq(d['h'].count('role="switch"'), 2, 'a switch per machine')
    check('data-offlimits="mba"' in d['h'] and d['h'].split('data-offlimits="mba"')[1].split('>')[0].strip().endswith('checked'),
          'mba is shown off limits (any case)')
    eq(sorted(d['posts']), ['dev/p1/off-limits', 'off-limits'], 'saved here and on the peer')
    eq(d['off'], ['MBA', 'desk'], 'shown at once')


if __name__ == '__main__':
    for t in (test_aliases, test_refuse, test_settings_and_brief, test_guard_and_hook, test_control_settings, test_home_toggle):
        t()
    print('FAILED:\n' + '\n'.join(FAILED) if FAILED else 'ok')
    sys.exit(1 if FAILED else 0)
