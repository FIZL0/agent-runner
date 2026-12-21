import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import app_user as A

bad = []
def ok(c, m):
    print(('ok  ' if c else 'FAIL') + ' ' + m)
    c or bad.append(m)

ok(A.block({}) is None, 'no block, no pass')
ok(A.block({'app_user': {'start': 'a', 'shot': 'b'}}) is None, 'no stop, no pass')
c = A.block({'app_user': {'start': 's.sh', 'shot': 'shot.sh', 'stop': 'stop.sh', 'every': 5, 'off_limits': ['sending']}})
ok(c and c['every'] == 5 and c['tokens'] == A.TOKENS, 'block read with defaults')
ok(A.tagged('(app use) try search') and A.tagged('- [ ] **F9** (app use) x') and not A.tagged('try (app use)'), 'tag')
ok(A.commit_of('(app use) at commit abc1234') == 'abc1234' and A.commit_of('x') is None, 'commit')
b = A.brief(c, '(app use) commit abc1234')
for w in ('s.sh', 'shot.sh', 'stop.sh', 'sending', 'abc1234', 'expected', 'the screen changed', 'usable',
          'reproduce', 'at most 5', 'crash', 'could not try', 'Tokens:', 'Delete screenshots',
          'cancel it once', 'empty and with something typed', 'how one cancel left it',
          'did not try', 'cannot set up', 'files a task', 'nothing set up', 'tall', 'short', 'far end', 'restarted', 'forgotten',
          'without asking'):
    ok(w in b, f'brief has {w!r}')
sys.exit(1 if bad else 0)
