"""F658: extra DNS names counted as this machine (Home's `own_names`) let the page's own requests in."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from email.message import Message  # noqa: E402

from agent_runner import trust  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


def hdrs(host, origin):
    m = Message()
    m['Host'] = host
    m['Origin'] = origin
    m['Sec-Fetch-Site'] = 'same-origin'
    return m


with tempfile.TemporaryDirectory() as d:
    os.environ['AGENT_RUNNER_HOME_CONFIG'] = d
    h = hdrs('runner.example.com', 'https://runner.example.com')
    check('another DNS name is not this machine by default', not trust.from_page('POST', '10.0.0.5', h))
    Path(d, 'home.json').write_text(json.dumps({'own_names': ['Runner.Example.com.']}))
    check('a name in own_names counts as this machine', trust.from_page('POST', '10.0.0.5', h))
    h2 = hdrs('evil.example.com', 'https://evil.example.com')
    check('a name not listed still does not', not trust.from_page('POST', '10.0.0.5', h2))
    check('another site\'s page is still refused',
          not trust.from_page('POST', '10.0.0.5', hdrs('runner.example.com', 'https://evil.example.com')))

sys.exit(1 if fails else 0)
