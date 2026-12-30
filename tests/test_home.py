"""[run] home: where a project's worktrees and plan clone live, its override, and the pre-0.13 places."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from _check import FAILED, eq, git, has

from agent_runner.config import Config

tmp = Path(tempfile.mkdtemp(prefix='agent-runner-home-'))
repo = tmp / 'proj'
repo.mkdir()
git(repo, 'init', '-q')
git(repo, 'commit', '-q', '--allow-empty', '-m', 'start')
env = os.environ.pop('AGENT_RUNNER_HOME')

print('home defaults to ~/runs/<repo>, and the worktrees and plan clone go in it')
(repo / 'runner.toml').write_text('[plan]\nrepo = "https://example.invalid/proj-plan.git"\n', encoding='utf-8')
c = Config(repo)
eq(c.home, Path('~/runs/proj').expanduser(), 'the default home is ~/runs/<repo>')
eq(c.slots_dir, c.home, 'the worktrees live in it')
eq(c.plan_dir, c.home / 'plan', 'and so does the plan clone')

print('[run] home and AGENT_RUNNER_HOME override it')
home = (tmp / 'mine/{repo}').as_posix()
(repo / 'runner.toml').write_text(f'[run]\nhome = "{home}"\n', encoding='utf-8')
eq(Config(repo).home, tmp / 'mine/proj', '[run] home, with {repo} filled in')
os.environ['AGENT_RUNNER_HOME'] = str(tmp / 'machine/{repo}')
eq(Config(repo).home, tmp / 'machine/proj', 'AGENT_RUNNER_HOME wins: one machine, without editing the shared config')

eq(Config(repo).slots_dir, tmp / 'machine/proj', 'the worktrees are in home')

print('`agent-runner home` answers scripts from the same settings')
from _check import run  # noqa: E402
eq(run(repo, 'home').stdout.strip(), str(tmp / 'machine/proj'), '`home` prints it')
eq(run(repo, 'home', 'slots').stdout.strip(), str(tmp / 'machine/proj'), '`home slots` prints the worktrees')
eq(run(repo, 'home', 'bogus').returncode, 2, 'anything else is a usage error')

print("runner.local.toml: one machine's settings over runner.toml, never shared, never rewritten")
from agent_runner.config import LOCAL, ensure_local  # noqa: E402
from _check import check  # noqa: E402
(repo / 'runner.toml').write_text('[run]\nslots = 3\nweekly_max = 90\nmodel = "opus"\n', encoding='utf-8')
f = ensure_local(repo)
eq(f, repo / LOCAL, 'run makes it in the main checkout')
r = Config(repo).run
eq((r['slots'], r['weekly_max'], r['model']), (3, 90, 'opus'), 'the made file is all comments: it changes nothing')
check(LOCAL not in git(repo, 'status', '--porcelain', '--untracked-files=all'), 'and git does not see it')
eq(git(repo, 'check-ignore', LOCAL), LOCAL, 'it is ignored (the clone\'s .git/info/exclude)')
f.write_text('[run]\nweekly_max = 50\nslots = 1\n', encoding='utf-8')
r = Config(repo).run
eq((r['slots'], r['weekly_max'], r['model']), (1, 50, 'opus'), 'its keys win; the rest stay runner.toml\'s')
ensure_local(repo)
eq(f.read_text(encoding='utf-8'), '[run]\nweekly_max = 50\nslots = 1\n', 'and a run never rewrites it')
exclude = repo / '.git/info/exclude'
eq(exclude.read_text(encoding='utf-8').count(f'/{LOCAL}'), 1, 'nor adds it to the excludes twice')
f.write_text('[agent-runner.run]\nweekly_max = 40\n', encoding='utf-8')
eq(Config(repo).run['weekly_max'], 40, 'it may wrap its tables in [agent-runner] too')
f.write_text('[run\n', encoding='utf-8')
try:
    Config(repo)
except SystemExit as e:
    check(LOCAL in str(e), 'a broken one stops the run naming the file', str(e))
else:
    check(False, 'a broken one stops the run naming the file')
f.unlink()

print('removed and unknown keys: still runs, and the run log says what to change')
(repo / 'runner.toml').write_text('[run]\nslotz = 2\nmode = "d"\n[kit]\nanything = 1\n', encoding='utf-8')
c = Config(repo)
eq(len(c.warnings), 2, 'one line per stale key, none for a table that is not ours')
check(any('mode is ignored' in w for w in c.warnings), 'a removed key says what to do instead')
check(any('did you mean slots' in w for w in c.warnings), 'a typo gets the nearest setting')
(repo / 'runner.toml').write_text('[run]\nslots = 3\n', encoding='utf-8')
eq(Config(repo).warnings, [], 'a clean config says nothing')

print('the guide: printed, and kept installed as a Claude Code skill')
from agent_runner import guide  # noqa: E402
eq(run(repo, 'guide').returncode, 0, '`guide` prints it')
for name in guide.TOPICS:  # C2: one branch's page each, behind a pointer in GUIDE and the control brief
    r = run(repo, 'guide', name)
    check(r.returncode == 0 and r.stdout.startswith('# ') and '{' not in r.stdout, f'`guide {name}` prints its page')
    check(f'agent-runner guide {name}' in guide.GUIDE, f'and GUIDE points at it')
eq(run(repo, 'guide', 'nope').returncode, 2, 'an unknown topic is a usage error')
from agent_runner.runner import PROMPT  # noqa: E402
check(guide.SAFE_SHELL in guide.GUIDE and guide.SAFE_SHELL in PROMPT, 'the shell-safety rules: in the guide and the agents\' prompt alike')
cc = tmp / 'claude'
os.environ['CLAUDE_CONFIG_DIR'] = str(cc)
eq(guide.install(), '', 'no Claude config dir: nothing written')
cc.mkdir()
check(guide.install(), 'installed, and the run log says so')
check(guide.skill_file().read_text(encoding='utf-8').startswith('---\nname: agent-runner'), 'as a skill')
eq(guide.install(), '', 'the same text: left alone, nothing said')
guide.skill_file().write_text('old', encoding='utf-8')
check(guide.install(), 'another runner version\'s text: rewritten')
guide.skill_file().unlink()
r = run(repo, '--version')
check(guide.skill_file().is_file() and 'installed the agent-runner skill' in r.stderr, '--version installs it too, said on stderr')
eq(r.stdout.strip().split()[0], 'agent-runner', 'and stdout stays the command\'s own')

print("the rules file gets one line pointing at the skill, committed")
g = lambda *a: __import__('agent_runner.gitops', fromlist=['git']).git(*a, cwd=repo)
eq(guide.point_rules(Config(repo), g), '', 'no rules file: none is made')
(repo / 'AGENTS.md').write_text('# Rules\nBuild with make.', encoding='utf-8')
git(repo, 'add', 'AGENTS.md')
git(repo, 'commit', '-qm', 'rules')
(repo / 'AGENTS.md').write_text('# Rules\nBuild with make.\nmine, uncommitted\n', encoding='utf-8')
eq(guide.point_rules(Config(repo), g), '', 'not into a file somebody is editing')
git(repo, 'checkout', '--', 'AGENTS.md')
check(guide.point_rules(Config(repo), g), 'AGENTS.md gets the pointer')
has((repo / 'AGENTS.md').read_text(encoding='utf-8'), r'Build with make\.\n\nTasks: .*agent-runner guide', 'appended')
eq(git(repo, 'status', '--porcelain', 'AGENTS.md'), '', 'and committed')
eq(guide.point_rules(Config(repo), g), '', 'only once')
has((repo / 'AGENTS.md').read_text(encoding='utf-8'), r'Asked to do something now\? Use `\S+ take', 'it says to take "do it now" work')
cmd = Config(repo).run['command'] or 'agent-runner'
(repo / 'AGENTS.md').write_text(f'# Rules\n\n{guide.OLD_POINTERS[0].format(cmd=cmd)}\nmore rules\n', encoding='utf-8')
git(repo, 'commit', '-qam', 'an older pointer')
check(guide.point_rules(Config(repo), g).startswith('updated'), 'an older pointer line is rewritten')
eq((repo / 'AGENTS.md').read_text(encoding='utf-8'), f'# Rules\n\n{guide.POINTER.format(cmd=cmd)}\nmore rules\n',
   'in place, once')

print('F148, F150: running first, then idle or paused, those off at the bottom, by name in each group')
from agent_runner import home as H  # noqa: E402
states = {'Echo': 'idle', 'alpha': 'off', 'bravo': 'running', 'Charlie': 'off', 'delta': 'running', 'foxtrot': 'running'}
for n in states:
    (tmp / 'f148' / n).mkdir(parents=True)
reg = {'projects': [str(tmp / 'f148' / n) for n in reversed(states)], 'hidden': [], 'scan': []}
rows = H.project_rows(reg, row=lambda key, root: {'key': key, 'name': root.name, 'state': states[root.name],
                                                  'paused': root.name == 'delta'})
eq([r['name'] for r in rows], ['bravo', 'foxtrot', 'delta', 'Echo', 'alpha', 'Charlie'],
   'running by name, then idle or paused, then off')

print('B764b: a wrong [run] agent does not hide the run from Home, and Home says it')
from unittest import mock  # noqa: E402
from agent_runner import web as W  # noqa: E402
(repo / LOCAL).unlink(missing_ok=True)
for agent in ('pi', 'nosuchagent'):
    (repo / 'runner.toml').write_text(f'[run]\nagent = "{agent}"\n', encoding='utf-8')
    Config(repo).notes('web.url').write_text('http://box:45678/?t=abc123\n', encoding='utf-8')
    with mock.patch('agent_runner.cmds.run_info', return_value={'up': True}):
        eq(H.run_link(repo), (45678, 'abc123'), f'agent = {agent}: the run page still has its port')
    row = H.project_row('p', repo, info=lambda r: {'up': False}, needs=lambda r: (0, []))
    has(row['agent_problem'], rf"\[run\] agent = '{agent}'", 'and Home says what is wrong')
check('p.agent_problem' in W.PAGE.read_text(encoding='utf-8') and 'S.snap.agent_problem' in W.PAGE.read_text(encoding='utf-8'),
      'in All projects and on the Run card')

print('F461: home install sets up https without a prompt, and asks once whether to trust the tailnet')
from agent_runner import page_https as PH  # noqa: E402
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'homecfg')
plain = ['http://box:8770/?t=x']
yes = lambda t: '/usr/bin/' + t  # noqa: E731
with mock.patch.object(PH, 'not_connected', lambda: False), \
        mock.patch.object(H, 'home_urls', lambda port, https=None: ['https://box.ts.net:8771/?t=x'] + plain):
    ran, said = [], []
    got = H.offer_https(8770, plain, call=lambda c: ran.append(c) or (0, ''), out=said.append,
                        ask=lambda q: 1 / 0, which=yes, status=lambda: {})
    eq(ran, [['tailscale', 'serve', '--bg', '--https=8771', 'http://127.0.0.1:8770']], 'serve made, no prompt')
    eq(got[0], 'https://box.ts.net:8771/?t=x', 'https link first')
    ran, said = [], []
    got = H.offer_https(8770, plain, call=lambda c: ran.append(c) or (0, ''), out=said.append, which=yes,
                        status=lambda: {'TCP': {'8771': {}}})
    eq((ran, got), ([], plain), 'port 8771 taken: nothing run')
    has(said[-1], r'http only \(Tailscale Serve already uses port 8771', 'and says why')
with mock.patch.object(PH, 'not_connected', lambda: True):
    said = []
    H.offer_https(8770, plain, call=lambda c: 1 / 0, out=said.append, which=yes)
    has(said[-1], r'http only \(Tailscale is not connected', 'not connected: says why')
eq(H.ask_tailnet(out=print, tty=False), False, 'not a tty: no question')
eq(H.ask_tailnet(out=print, ask=lambda q: False), False, 'a no: tailnet not added')
eq(H.load_registry()['trusted_networks'], [], 'nothing trusted')
eq(H.ask_tailnet(out=print, ask=lambda q: 1 / 0), False, 'a no is not asked again')
(tmp / 'homecfg' / 'tailnet-asked').unlink()
asked = []
eq(H.ask_tailnet(out=print, ask=lambda q: asked.append(q) or True), True, 'a yes adds tailnet')
eq(H.load_registry()['trusted_networks'], ['tailnet'], 'tailnet is trusted')
has(asked[0], 'Anyone on the tailnet can then do everything', 'the question warns')
eq(H.ask_tailnet(out=print, ask=lambda q: 1 / 0), False, 'trusted already: not asked again')

print("F693: Home's page reads and edits the trusted networks, through the same code as `home trust`")
import http.client  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
from agent_runner.home_page import save_trusted  # noqa: E402
ok, out, nets = save_trusted(['tailnet', 'not a/net', '10.0.0.0/8'])
check(not ok and 'not a/net' in out, 'a bad entry is refused, and named')
eq(nets, ['tailnet'], 'and nothing is saved')
ok, out, nets = save_trusted([' 10.0.0.0/8 ', '', '10.0.0.0/8'])
check(ok, f'a good list saves: {out}')
eq(H.load_registry()['trusted_networks'], ['10.0.0.0/8'], 'the list is what was given: trimmed, once, tailnet gone')
srv = H.HomeServer('HOMETOKEN', 0, '127.0.0.1', roots=lambda: [], rows=lambda: [], link=lambda r: None)
threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()


def tcall(method, path, body=None):
    c = http.client.HTTPConnection('127.0.0.1', srv.server_address[1], timeout=10)
    c.request(method, path, json.dumps(body).encode() if body is not None else None,
              {'Content-Type': 'application/json'})
    r = c.getresponse()
    data = json.loads(r.read())
    c.close()
    return r.status, data


st, d = tcall('GET', '/trusted?t=HOMETOKEN')
eq((st, [n['name'] for n in d['networks']]), (200, ['10.0.0.0/8']), 'GET /trusted lists them')
eq(tcall('GET', '/trusted')[0], 403, 'not without the key')
st, d = tcall('POST', '/trusted?t=HOMETOKEN', {'networks': ['tailnet', '192.168.1.0/24']})
check(d['ok'], 'POST /trusted saves')
eq(H.load_registry()['trusted_networks'], ['tailnet', '192.168.1.0/24'], 'into the registry')
st, d = tcall('POST', '/trusted?t=HOMETOKEN', {'networks': ['999.1.1.1/40']})
check(not d['ok'] and d['networks'][0]['name'] == 'tailnet', 'a bad network: refused, the list as it was')
srv.shutdown()
srv.server_close()
os.environ.pop('AGENT_RUNNER_HOME_CONFIG')

print('F698: All projects reads the newest question\'s options and a stuck run')
import json as _json  # noqa: E402
import subprocess as _sp  # noqa: E402
from agent_runner import red_main  # noqa: E402
p7 = tmp / 'p698'
p7.mkdir()
git(p7, 'init', '-q')
(p7 / 'runner.toml').write_text('', encoding='utf-8')
(p7 / 'plan').mkdir()
(p7 / 'plan' / 'TODO.md').write_text(
    '# Tasks\n\n'
    '- [ ] **F1** look BLOCKED: DECIDE: Which look for the page? [Full (recommended) / Small] https://x.invalid/c1 (asked 2026-12-05 17:08)\n'
    '- [ ] **F2** pick BLOCKED: DECIDE: Pick one? (from its file)\n'
    '- [ ] **F3** words BLOCKED: DECIDE: What should it say?\n'
    '- [ ] **F4** more work\n', encoding='utf-8')
(p7 / '.runner' / 'asks').mkdir(parents=True)
(p7 / '.runner' / 'asks' / 'F2.json').write_text(_json.dumps({'options': [{'name': 'Red'}, {'name': 'Blue', 'rec': True}]}), encoding='utf-8')
eq(H.ask_options(p7, ['F1', 'F2', 'F3']),
   {'F1': [{'name': 'Full', 'rec': True}, {'name': 'Small', 'rec': False}],
    'F2': [{'name': 'Blue', 'rec': True}, {'name': 'Red', 'rec': False}]},
   "a bracket on the plan line, the ask file's options; none for a question without")
eq(H.ask_options(p7, ['F3']), {}, 'only the ids asked for')
eq(H.stuck_said(p7, {'up': True, 'idle': True, 'running': {}, 'state': 'idle'}, 2), 'Idle with 2 tasks queued', 'idle with tasks queued')
eq(H.stuck_said(p7, {'up': True, 'idle': True, 'running': {}, 'state': 'paused'}, 2), '', 'not when paused')
eq(H.stuck_said(p7, {'up': True, 'idle': False, 'running': {'1': 'F4'}}, 2), '', 'not while a task runs')
eq(H.stuck_said(p7, {'up': True, 'idle': True}, 0), '', 'not with nothing queued')
eq(H.stuck_said(p7, {'up': False}, 3), '', 'off and stopped cleanly: not stuck')
(p7 / '.runner' / 'STATE').write_text(_json.dumps({'running': {'1': 'F4'}, 'stopping': False}), encoding='utf-8')
eq(H.stuck_said(p7, {'up': False}, 3), 'Its run went down with 1 task on it', 'down with a task on it')
with open(p7 / 'plan' / 'TODO.md', 'a', encoding='utf-8') as f:
    f.write(f'- [ ] **B9** (critical) main {red_main.MARK}: fix it\n')
eq(H.stuck_said(p7, {'up': True, 'running': {'1': 'F4'}}, 1), 'Its main branch fails the test gate', 'its main branch fails the gate')
eq(H.stuck_said(p7, {'up': False}, 1), 'Its main branch fails the test gate', 'its main branch fails the gate, run off too')
eq(H.action_argv('answer', 'F1 Full'), ['plan', 'confirm', 'F1', 'Full'], 'an option answers with plan confirm')
eq((H.action_argv('answer', 'F1'), H.action_argv('answer', 'rm -rf x')), (None, None), 'no answer, no id: refused')
calls, ups = [], [True, True, False, False]
r = H.restart_run(p7, call=lambda root, argv, t: calls.append(argv) or _sp.CompletedProcess(argv, 0, 'started', ''),
                  info=lambda root: {'up': ups.pop(0)})
eq((calls, r['ok']), ([['stop', '--force'], []], True), 'Restart: stop now, wait for it to go down, start')
calls.clear()
H.restart_run(p7, call=lambda root, argv, t: calls.append(argv) or _sp.CompletedProcess(argv, 0, '', ''), info=lambda root: {'up': False})
eq(calls, [[]], 'a run that is down only starts')
row = H.project_row('k', p7, info=lambda r: {'up': True}, facts=lambda r, run: {}, needs=lambda r: (1, ['F1 - Which look?']),
                    plan=lambda r: {}, opts=lambda r, ids: {i: ['o'] for i in ids}, stuck=lambda r, run, n: 'why')
eq((row['options'], row['stuck']), ({'F1': ['o']}, 'why'), "a project's row carries its options and why it is stuck")
row = H.project_row('k', p7, info=lambda r: {'up': True, 'running': {}, 'merging': ['B9']}, facts=lambda r, run: {},
                    needs=lambda r: (0, []), plan=lambda r: {}, opts=lambda r, ids: {}, stuck=lambda r, run, n: '')
eq((row['state'], H.row_group(row)), ('running', 0), 'B1317: a run merging with no task running is busy, not idle')

print('F699: the week\'s usage with Pause all at 90%, pins, what landed and failed today')
from agent_runner import home_extras as X  # noqa: E402
eq(X.week_usage(lambda: {'seven_day': {'utilization': 91.6, 'resets_at': 'R1'}}), {'pct': 92, 'resets': 'R1'}, 'the week from the kept reading')
eq((X.week_usage(lambda: None), X.week_usage(lambda: {'seven_day': None})), (None, None), 'no reading: none')
rows = [{'key': 'a', 'root': '/a', 'state': 'running'}, {'key': 'b', 'root': '/b', 'state': 'idle', 'paused': True},
        {'key': 'c', 'root': '/c', 'state': 'off'}]
use = {'pct': 90, 'resets': 'R1'}
eq([r['key'] for r in X.pause_due(rows, use, {'pause_all_at': True})], ['a'], 'at 90%: every run up and not paused')
eq(X.pause_due(rows, use, {'pause_all_at': False}), [], 'switch off: none')
eq(X.pause_due(rows, {'pct': 89, 'resets': 'R1'}, {'pause_all_at': True}), [], 'under 90%: none')
eq(X.pause_due(rows, use, {'pause_all_at': True, 'paused_week': 'R1'}), [], 'once a week: a run resumed by hand stays on')
eq(X.set_pin({'pinned': ['a']}, 'b', True)['pinned'], ['a', 'b'], 'pin')
import time as _t  # noqa: E402
for res, want in (({'ok': False}, None), ({'ok': True}, 'R1')):
    saved, did = [], []
    X.pause_all_check(rows, use, lambda root, n, res=res: did.append(str(root)) or res, lambda: {'pause_all_at': True},
                      lambda reg: saved.append(reg['paused_week']))
    end = _t.monotonic() + 5
    while not did and _t.monotonic() < end:
        _t.sleep(0.02)
    with X._PAUSING:  # the check's thread holds it until it is through
        pass
    eq((did, saved[-1] if saved else None), (['/a'], want), f'pause all: the week is kept only when every pause worked ({want})')
eq(X.set_pin({'pinned': ['a', 'b']}, 'a', False)['pinned'], ['b'], 'unpin')
ev = tmp / 'ev699.jsonl'
day = '2026-12-08'
ev.write_text('\n'.join(_json.dumps(e) for e in [
    {'at': '2026-12-07T10:00:00', 'kind': 'landed', 'id': 'F0'},
    {'at': f'{day}T09:00:00', 'kind': 'parked', 'id': 'F1', 'why': 'merge conflict'},
    {'at': f'{day}T10:00:00', 'kind': 'landed', 'id': 'F2'},
    {'at': f'{day}T11:00:00', 'kind': 'no commits', 'id': 'F3'},
    {'at': f'{day}T12:00:00', 'kind': 'landed', 'id': 'F1'}]) + '\n', encoding='utf-8')
t = X.today_said(ev, day, {'F2': 'Two'})
eq(t['landed'], [{'id': 'F1', 'title': 'F1'}, {'id': 'F2', 'title': 'Two'}], 'landed today, newest first, with titles')
eq(t['failed'], [{'id': 'F3', 'title': 'F3', 'why': 'no commits'}], 'failed today; one that landed after failing is landed')
eq(X.today_said(tmp / 'none.jsonl', day), {'landed': [], 'failed': []}, 'no event log: nothing')
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'cfg699')
H.change_registry(lambda reg: X.set_pin(reg, 'a', True))
H.change_registry(lambda reg: reg.update(pause_all_at=True, paused_week='R1'))
r9 = H.load_registry()
eq((r9['pinned'], r9['pause_all_at'], r9['paused_week']), (['a'], True, 'R1'), 'pins and the switch are kept in the registry')
os.environ.pop('AGENT_RUNNER_HOME_CONFIG')

print("F700: '+ Task', 'Release ready', a project's Needs you snoozed for a day")
eq(H.action_argv('task', 'B  Fix the thing '), ['plan', 'add', 'B', 'Fix the thing'], '+ Task: plan add KIND TEXT')
eq([H.action_argv('task', a) for a in ('Z words', 'F ', '')], [None, None, None], 'a bad kind or no words: refused')
eq((X.release_ready([{'id': 'V3'}, {'id': 'F1'}]), X.release_ready([{'id': 'F1'}, {'id': 'V3'}]), X.release_ready([])),
   ('V3', '', ''), 'a release is ready when it is the first open task')
row = H.project_row('k', p7, info=lambda r: {'up': False}, facts=lambda r, run: {}, needs=lambda r: (0, []),
                    plan=lambda r: {'queue': [{'id': 'V2', 'title': 'Release'}]}, opts=lambda r, ids: {}, stuck=lambda r, run, n: '',
                    today=lambda r: {'landed': [], 'failed': []})
eq(row['release'], 'V2', "a project's row carries its ready release")
row = H.project_row('k', p7, info=lambda r: {'up': True, 'running': {'s1': 'F1'}}, facts=lambda r, run: {}, needs=lambda r: (0, []),
                    plan=lambda r: {'queue': [{'id': 'F1', 'title': 'One'}, {'id': 'V2', 'title': 'Release'}]},
                    opts=lambda r, ids: {}, stuck=lambda r, run, n: '', today=lambda r: {'landed': [], 'failed': []})
eq(row['release'], '', 'a task ahead of the release still running: not ready')
reg = X.set_snooze({'snoozed': {'old': 5.0}}, 'a', True, 100.0)
eq(reg['snoozed'], {'a': 100.0 + X.SNOOZE_FOR}, 'snooze: a day from now; one past due goes')
eq((X.snoozed_now(reg, 200.0), X.snoozed_now(reg, 100.0 + X.SNOOZE_FOR + 1)), ({'a': 100.0 + X.SNOOZE_FOR}, {}), 'it comes back after a day')
eq(X.set_snooze(reg, 'a', False, 200.0)['snoozed'], {}, 'Wake')
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'cfg700')
H.change_registry(lambda g: X.set_snooze(g, 'a', True, _t.time()))
eq(list(H.load_registry()['snoozed']), ['a'], 'a snooze is kept in the registry')
os.environ.pop('AGENT_RUNNER_HOME_CONFIG')

os.environ['AGENT_RUNNER_HOME'] = env
raise SystemExit(1 if FAILED else print('\nall checks passed'))
