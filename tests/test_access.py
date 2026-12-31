"""F525a: the sign-in mode (agent_runner/access.py)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import access  # noqa: E402
import os  # noqa: E402


import atexit  # noqa: E402
import shutil  # noqa: E402

# B1346: every device folder under one root removed at exit: thousands leaked into /tmp ran it out of inodes
_ROOT = tempfile.mkdtemp(prefix='access-test-config-')
atexit.register(shutil.rmtree, _ROOT, True)


def fresh_device():
    """A device file of its own (F590 keeps the answer per machine)."""
    os.environ['XDG_CONFIG_HOME'] = tempfile.mkdtemp(dir=_ROOT)


fresh_device()

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


L, LAN = '127.0.0.1', '192.168.1.20'
check('localhost always in with the key', all(access.lets_in(m, L, True, False) for m in access.MODES))
check('localhost ::1 counts', access.lets_in('here', '::1', True, False))
check('here keeps the network out', not access.lets_in('here', LAN, True, True))
check('invited needs the key', access.lets_in('invited', LAN, True, False) and not access.lets_in('invited', LAN, False, True))
check('everyone: key or trusted network', access.lets_in('everyone', LAN, True, False) and access.lets_in('everyone', LAN, False, True))
check('everyone still needs one of them', not access.lets_in('everyone', LAN, False, False))
check('no key is never in', not access.lets_in('here', L, False, False))
check('unknown client is not local', not access.lets_in('here', None, True, False))

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    check('default is here, not chosen', access.mode(root) == 'here' and not access.chosen(root))
    asked = []
    said = access.offer_cli(root, 'http://box:8770/', ask=lambda q: asked.append(q) or 'x' if len(asked) < 1 else 'anyone',
                            say=lambda s: None)
    check('CLI asks, says the address', bool(asked) and 'http://box:8770/' in asked[0])
    check('CLI answer kept', access.mode(root) == 'everyone' and access.chosen(root) and 'anyone on the network' in said)
    check('asked only once', access.offer_cli(root, ask=lambda q: 1 / 0) is None)
    access.choose(root, 'invited')
    check('changeable', access.mode(root) == 'invited')
    try:
        access.choose(root, 'nope')
        check('bad mode refused', False)
    except ValueError:
        check('bad mode refused', True)

fresh_device()
with tempfile.TemporaryDirectory() as d:
    one, two = Path(d) / 'one', Path(d) / 'two'
    access.offer_cli(one, ask=lambda q: 'invited', say=lambda s: None)
    check('a second project on this machine is not asked', access.offer_cli(two, ask=lambda q: 1 / 0) is None)
    check('and has the same answer', access.mode(two) == 'invited' and not access.path(one).exists())
    q = access.question('http://box:8770/')
    check('the prompt is one short line', '\n' not in q and len(q) <= 80)
    import re
    js = (Path(access.__file__).parent / 'page' / '191-access.js').read_text()
    line = re.search(r'<span>(.*?)</span>', js).group(1)
    check('the popup: its question and one short line', '<b>Who can open the run page?</b>' in js and len(line) <= 60)

fresh_device()
with tempfile.TemporaryDirectory() as d:
    old, new = Path(d) / 'old', Path(d) / 'new'
    access.path(old).parent.mkdir(parents=True)
    access.path(old).write_text('{"mode": "everyone"}\n')
    check('an old access.json moves over', access.mode(old) == 'everyone' and not access.path(old).exists())
    check('and answers for every project', access.chosen(new) and access.mode(new) == 'everyone')

fresh_device()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    access.choose(root, 'here')  # the page answered first
    check('page answer stops the CLI question', access.offer_cli(root, ask=lambda q: 1 / 0) is None)
    fresh_device()
    check('Ctrl-D leaves it unchosen', access.offer_cli(Path(d) / 'x', ask=lambda q: (_ for _ in ()).throw(EOFError),
                                                         say=lambda s: None) is None)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import json  # noqa: E402
from _web import fake_repo, get, post  # noqa: E402
from agent_runner import web as W  # noqa: E402

fresh_device()
with tempfile.TemporaryDirectory() as d:
    repo = fake_repo(Path(d))
    token = W.web_token()
    srv = W.serve(token, 0, '127.0.0.1', snap=lambda: {})
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        got = json.loads(get(f'{base}/access?t={token}')[1])
        check('the page asks at first', got['ask'] is True and got['mode'] == 'here')
        check('not without the key', get(f'{base}/access')[0] == 403 and post(f'{base}/access', {'mode': 'everyone'})[0] == 403)
        code, out = post(f'{base}/access?t={token}', {'mode': 'invited'})
        check('the page answers', code == 200 and access.mode(repo) == 'invited')
        check('the page asks only once', json.loads(get(f'{base}/access?t={token}')[1])['ask'] is False)
        check('then the CLI does not ask', access.offer_cli(repo, ask=lambda q: 1 / 0) is None)
        check('localhost still in once invited', get(f'{base}/snapshot?t={token}')[0] == 200)
        check('a bad mode is refused', post(f'{base}/access?t={token}', {'mode': 'x'})[0] == 400)
    finally:
        srv.stop()

sys.exit(1 if fails else 0)
