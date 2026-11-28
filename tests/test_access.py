"""F525a: the sign-in mode (agent_runner/access.py)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import access  # noqa: E402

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

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    access.choose(root, 'here')  # the page answered first
    check('page answer stops the CLI question', access.offer_cli(root, ask=lambda q: 1 / 0) is None)
    check('Ctrl-D leaves it unchosen', access.offer_cli(Path(d) / 'x', ask=lambda q: (_ for _ in ()).throw(EOFError),
                                                         say=lambda s: None) is None)

sys.exit(1 if fails else 0)
