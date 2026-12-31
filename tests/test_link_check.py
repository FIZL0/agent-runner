"""F865c: the launcher's other-devices link host lookup, with stubbed resolvers (no real DNS)."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import cmds, link_check as LC, theme as TH  # noqa: E402

fails = 0


def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += 0 if ok else 1


def settle(row, until=2.0):
    end = time.monotonic() + until
    while time.monotonic() < end and row['link_check'].result is None:
        time.sleep(0.01)


def bad(host, port):
    raise OSError('Name or service not known')


calls = []


def good(host, port):
    calls.append(host)
    return [()]


gate = threading.Event()


def hang(host, port):
    gate.wait(5)
    raise OSError('late')


LC.RESOLVE = bad  # any lookup a test forgets to stub never touches DNS
LINK = 'https://box.tail1.ts.net/p/KEY/'
check('host of a link', LC.host_of(LINK) == 'box.tail1.ts.net')
check('no host for localhost or an IP', LC.host_of('http://localhost:1/') == '' and LC.host_of('http://100.1.2.3:8/') == '')

row = {'link': LINK}
check('no lookup unless the launcher asked for one', LC.note(row) == '' and 'link_check' not in row)

row = {'link': LINK, 'link_check': LC.ON}
LC.start(row, bad)
settle(row)
check('fails: one line says so', 'box.tail1.ts.net does not resolve' in LC.note(row))

row = {'link': LINK, 'link_check': LC.ON}
LC.start(row, good)
settle(row)
for _ in range(5):
    LC.note(row)
check('resolves: no line', LC.note(row) == '')
check('looked up once over many redraws', calls == ['box.tail1.ts.net'])

row = {'link': LINK, 'link_check': LC.ON}
t0 = time.monotonic()
LC.start(row, hang, timeout=0.2)
check('hangs: no wait for it', LC.note(row) == '' and time.monotonic() - t0 < 0.1)
time.sleep(0.3)
check('hangs: after the time limit a line says so', 'did not resolve within 0.2 s' in LC.note(row))
gate.set()

row = {'link': LINK, 'link_check': LC.ON, 'name': 'p', 'root': '/x', 'run': {'up': True}, 'local': 'http://localhost:7/p/KEY/'}
LC.start(row, bad)
settle(row)
check('launcher text shows the line', 'does not resolve' in cmds.launcher_text(row))
check('painted launcher text shows the line', 'does not resolve' in cmds.launcher_text(row, '', cmds.PickerPaint(TH.get('terminal'), 256, 120)))

sys.exit(1 if fails else 0)
