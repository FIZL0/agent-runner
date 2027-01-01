"""B1095: the run page's lab relay hands the lab its own token, also when Runner Home swapped it for the run's."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import web_lab  # noqa: E402

bad = 0


def check(got, want, what):
    global bad
    if got != want:
        bad += 1
        print(f'FAIL {what}: {got!r} != {want!r}')
    else:
        print(f'ok   {what}')


check(hasattr(web_lab, 'rewrite') or hasattr(web_lab, 'target'), False, 'B1310: the /lab/x/ relay and its rewriting are gone')
# F804a: the lab's example snapshot gets made-up changes to review, and presses on them answer as a run would
import json
import subprocess
import tempfile

PAGE = Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'


def logic_js(cases):
    """Run 063-lab-settings.logic.js and 064-lab-review.logic.js in node on `cases` ([function name, *args] each)."""
    js = ''.join((PAGE / n).read_text(encoding='utf-8') for n in ('063-lab-settings.logic.js', '064-lab-review.logic.js'))
    js += ("\nconst cases=JSON.parse(require('fs').readFileSync(0,'utf8'));"
           "process.stdout.write(JSON.stringify(cases.map(([fn,...a])=>eval(fn)(...a))));\n")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'lab.js').write_text(js, encoding='utf-8')
        r = subprocess.run(['node', str(Path(d) / 'lab.js')], input=json.dumps(cases), capture_output=True, text=True,
                           timeout=60)
    check(r.returncode, 0, 'node runs the lab script ' + r.stderr[-400:])
    return json.loads(r.stdout or 'null') or [None] * len(cases)

lab = {'machine': 'lab', 'example': True, 'review': [], 'needs_digest': {'line': 'Nothing waits.'}}
got = logic_js([['labReviewShown', lab, {}], ['labReviewShown', lab, {'F91': 'approve', 'F93': 'drop', 'B92': 'reopen'}],
                ['labReviewShown', {'machine': 'm', 'review': []}, {}],
                ['labReviewDone', {}, 'review_approve', {'pid': 'pitch2', 'keys': ['B94@1ab0003']}],
                ['labReviewDone', {'B94': 'approve'}, 'review_approve', {'pid': 'pitch2', 'keys': ['B94@1ab0003']}],
                ['labReviewDone', {}, 'act_other', {}], ['labReviewParse', '{"F91":"approve","zz":"x"}']])
full, part, real, ok, gone, other, parsed = got
check(len(full['review']), 2, 'two example pitches')
check(full['needs_review']['count'], 4, 'four changes wait')
check(all(c['diff'].startswith('diff --git') for r in full['review'] for c in r['changes']), True, 'each change has its code')
check([r['id'] for r in part['review']], ['pitch2'], 'a pitch with every change answered is gone')
check(real.get('needs_review'), None, 'a real snapshot stays as it is')
check(ok, {'kept': {'B94': 'approve'}, 'answer': {'ok': True, 'out': ''}}, 'Approve keeps the answer')
check(gone['answer']['ok'], False, 'an answered change waits no more')
check(other, None, 'other actions are not the lab review\'s')
check(parsed, {'F91': 'approve'}, 'only known changes are kept')

# B1310: /lab/open runs `agent-lab open --adapter <project> --chat --tailnet --json` and sends the browser to its url
import os  # noqa: E402

FAKE = r'''import json, os, sys
open(os.environ['FAKE_ARGS'], 'w').write(json.dumps(sys.argv[1:]))
code = int(os.environ.get('FAKE_CODE', '0'))
url = 'https://box.tail1.ts.net:10123/?t=lab' if code == 0 else 'http://127.0.0.1:5555/?t=lab'
print('lab: update: current', file=sys.stderr)
print(json.dumps({'url': url, 'local': 'http://127.0.0.1:5555/?t=lab', 'tailnet': url if code == 0 else ''}))
sys.exit(code)
'''


class FakeH:
    """Just enough of the run page's handler for web_lab.route."""
    def __init__(self, path):
        self.path, self.out, self.status, self.sent, self.hdrs = path, [], None, None, {}
        self.headers = {}
        self.server = type('S', (), {'token': 'tok'})()
        self.wfile = type('W', (), {'write': lambda s, b: self.out.append(b), 'flush': lambda s: None})()

    def allowed(self):
        return True

    def send(self, code, body, ctype=None):
        self.status, self.sent, self.ctype = code, body, ctype

    def send_response(self, code):
        self.status = code

    def send_header(self, k, v):
        self.hdrs[k] = v

    def end_headers(self):
        pass


with tempfile.TemporaryDirectory() as d:
    proj = Path(d) / 'lumen'
    (proj / 'tools' / 'lab').mkdir(parents=True)
    (proj / 'tools' / 'lab' / 'adapter.py').write_text('ADAPTER = None\n', encoding='utf-8')
    (Path(d) / 'fake.py').write_text(FAKE, encoding='utf-8')
    os.environ['AGENT_LAB'] = f'{sys.executable} {Path(d) / "fake.py"}'
    os.environ['FAKE_ARGS'] = str(Path(d) / 'args.json')
    web_lab.LAB_HOME = Path(d) / 'no-lab'
    web_lab.root = lambda: proj
    check(web_lab.adapter(proj), proj / 'tools' / 'lab' / 'adapter.py', 'an adapter at tools/lab/adapter.py is found')
    h = FakeH('/lab/open?t=tok')
    check(web_lab.route(h, 'GET', '/lab/open'), True, '/lab/open is the lab\'s')
    check(json.loads((Path(d) / 'args.json').read_text()), ['open', '--adapter', str(proj / 'tools' / 'lab' / 'adapter.py'), '--chat', '--tailnet', '--json'],
          'it runs agent-lab open on the project\'s adapter, on the tailnet')
    check((h.status, h.hdrs.get('Location')), (302, 'https://box.tail1.ts.net:10123/?t=lab'), 'it sends the browser to the https tailnet url')
    h = FakeH('/lab/open?t=tok&json=1')
    web_lab.route(h, 'GET', '/lab/open')
    check(json.loads(h.sent)['url'], 'https://box.tail1.ts.net:10123/?t=lab', '?json=1 answers the url')
    os.environ['FAKE_CODE'] = '3'
    h = FakeH('/lab/open?t=tok')
    web_lab.route(h, 'GET', '/lab/open')
    check((h.status, 'Tailscale is not up' in h.sent, 'http://127.0.0.1:5555/?t=lab' in h.sent), (200, True, True),
          'exit 3: the local address, with a note')
    os.environ['FAKE_CODE'] = '2'
    h = FakeH('/lab/open?t=tok&json=1')
    web_lab.route(h, 'GET', '/lab/open')
    check((h.status, json.loads(h.sent)['ok']), (502, False), 'a failed open says so')
    # B1296b: a lab that does not start says why on a readable page, with the last lines it printed and a way back
    h = FakeH('/lab/open?t=tok')
    web_lab.route(h, 'GET', '/lab/open')
    check((h.status, h.ctype or '', 'lab: update: current' in (h.sent or ''), 'href="/?t=tok#tools"' in (h.sent or ''),
           'color-scheme' in (h.sent or '')),
          (502, 'text/html; charset=utf-8', True, True, True), 'B1296b: exit 2: an HTML page with its output and a link to Tools')
    os.environ.pop('FAKE_CODE')
    for old in ('/lab', '/lab/here', '/lab/x/'):
        check(web_lab.route(FakeH(old), 'GET', old), False, f'{old} is not answered any more')
# B1172: in agent-lab's own checkout lab/adapter.py is the lab core, not an adapter
with tempfile.TemporaryDirectory() as d:
    al = Path(d) / 'agent-lab'
    (al / 'lab').mkdir(parents=True)
    (al / 'lab' / 'adapter.py').write_text('class Adapter:\n    pass\n')
    (al / 'adapters' / 'agent_lab').mkdir(parents=True)
    (al / 'adapters' / 'agent_lab' / 'adapter.py').write_text('ADAPTER = None\n')
    web_lab.LAB_HOME = Path(d) / 'elsewhere'
    check(web_lab.adapter(al), al / 'adapters' / 'agent_lab' / 'adapter.py', 'agent-lab checkout picks adapters/agent_lab')
    web_lab.LAB_HOME = al
    check(web_lab.adapter(al), al / 'adapters' / 'agent_lab' / 'adapter.py', 'agent-lab as LAB_HOME picks adapters/agent_lab')
# F817: a newer agent-lab (its checkout at a new commit) is installed before the lab starts; a failed upgrade still starts it
with tempfile.TemporaryDirectory() as d:
    saved = (web_lab.lab_rev, web_lab.upgrade_cmds, web_lab.STAMP, web_lab.shutil.which, os.environ.pop('AGENT_LAB', None))
    ran = []
    log = Path(d) / 'ran'
    web_lab.STAMP = Path(d) / 'stamp'
    web_lab.lab_rev = lambda: 'abc'
    web_lab.shutil.which = lambda n: '/bin/agent-lab' if n == 'agent-lab' else saved[3](n)
    web_lab.upgrade_cmds = lambda: [[sys.executable, '-c', f'open({str(log)!r}, "a").write("x")']]
    check(web_lab.agent_lab(), ['/bin/agent-lab'], 'agent-lab still starts after its upgrade')
    check(log.read_text() if log.exists() else '', 'x', 'a newer agent-lab is upgraded before launch')
    check(web_lab.STAMP.read_text().strip(), 'abc', 'the upgraded commit is kept')
    web_lab._tried.clear()
    web_lab.agent_lab()
    check(log.read_text(), 'x', 'the same commit is not upgraded again')
    web_lab.lab_rev = lambda: 'def'
    web_lab.upgrade_cmds = lambda: [[sys.executable, '-c', 'raise SystemExit(3)']]
    check(web_lab.agent_lab(), ['/bin/agent-lab'], 'a failed upgrade still starts the lab')
    check(web_lab.STAMP.read_text().strip(), 'abc', 'a failed upgrade keeps the old stamp')
    web_lab.lab_rev, web_lab.upgrade_cmds, web_lab.STAMP, web_lab.shutil.which = saved[:4]
# B1213: the own lab chat imports the checkout's agent_runner, so a new commit there is new lab code
with tempfile.TemporaryDirectory() as d:
    r = Path(d)
    (r / 'tools').mkdir()
    (r / 'agent_runner').mkdir()
    (r / 'tools' / 'lab_chat.py').write_text('x\n')
    (r / 'tools' / 'lab.py').write_text('x\n')
    (r / 'agent_runner' / 'web.py').write_text('a = 1\n')
    git = ['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@t']
    subprocess.run([*git, 'init', '-q'], check=True)
    subprocess.run([*git, 'add', '.'], check=True)
    subprocess.run([*git, 'commit', '-qm', 'one'], check=True)
    before = web_lab.rev_of(r)
    (r / 'agent_runner' / 'web.py').write_text('a = 2\n')
    subprocess.run([*git, 'commit', '-qam', 'two'], check=True)
    check(web_lab.rev_of(r) != before, True, 'a new commit of the checkout\'s agent_runner is a new lab rev')
# B1213: a lab that never says its port is killed and reaped, not left behind as a process
saved = web_lab.command
web_lab.command = lambda r: ([sys.executable, '-c', 'print("no port", flush=True); import time; time.sleep(60)'], Path('.'))
procs = []
real = web_lab.sp.Popen


def spy(*a, **k):
    p = real(*a, **k)
    procs.append(p)
    return p


web_lab.sp.Popen = spy
try:
    check(web_lab.start(Path('/nonexistent-b1213')), 0, 'a lab with no port line does not start')
    check(bool(procs) and procs[0].returncode is not None, True, 'the failed lab is reaped')
finally:
    web_lab.sp.Popen, web_lab.command = real, saved
# B1296a: a project whose runner.toml has a [run.tools.lab] entry with a page shows that one Lab, not the built-in too
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / 'iFizBox'
    (p / 'tools' / 'lab').mkdir(parents=True)
    (p / 'tools' / 'lab' / 'adapter.py').write_text('ADAPTER = None\n')
    web_lab.LAB_HOME = Path(d) / 'elsewhere'
    check(web_lab.adapter(p), p / 'tools' / 'lab' / 'adapter.py', 'tools/lab/adapter.py is the adapter')
    check(web_lab.here(p), True, 'an adapter alone: the built-in Lab')

    class Cfg:
        root = p
        run = {'tools': {'lab': {'page': ':8765', 'start': 'x', 'check': 'true'}}}
    saved_c = web_lab.S.C
    web_lab.S.C = Cfg()
    try:
        check(web_lab.here(p), False, '[run.tools.lab] with a page: no built-in Lab')
        Cfg.run = {'tools': {'lab': {'check': 'true'}}}
        check(web_lab.here(p), True, 'a lab tool with no page keeps the built-in Lab')
    finally:
        web_lab.S.C = saved_c
js = (Path(__file__).resolve().parent.parent / 'agent_runner' / 'page' / '099-labown.logic.js')
r = subprocess.run(['node', '-e', (js.read_text(encoding='utf-8') if js.is_file() else '') +
                    ';const c=JSON.parse(require("fs").readFileSync(0,"utf8"));'
                    'process.stdout.write(JSON.stringify(c.map(t=>typeof labOwnTool==="function"&&labOwnTool(t))))'],
                   input=json.dumps([[{'name': 'lab', 'source': 'runner.toml', 'page': ':8765'}],
                                     [{'name': 'lab', 'source': 'runner.toml'}],
                                     [{'name': 'lab', 'source': 'device', 'page': ':1'}], []]),
                   capture_output=True, text=True, timeout=60)
check(json.loads(r.stdout or 'null'), [True, False, False, False],
      'the Tools page knows the project has its own Lab (so it hides the built-in card) ' + r.stderr[-300:])
sys.exit(1 if bad else 0)
