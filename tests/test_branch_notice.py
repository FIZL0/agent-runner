"""F731c: the 'main has moved' notice of a branch (agent_runner/branch_notice.py)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import branch_notice as N, branch_queue as L  # noqa: E402

fails = 0


def eq(got, want, what):
    global fails
    ok = got == want
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else f'\n         got {got!r}\n         want {want!r}'))
    fails += not ok


def raises(f, what):
    global fails
    try:
        f()
    except ValueError:
        print('  ok   ' + what)
        return
    print('  FAIL ' + what)
    fails += 1


eq([p for p in ('branch_tab', 'push', 'overview', 'needs_you') if N.shown_on(p)], ['branch_tab'],
   'the notice shows only on the branch tab')
eq(N.shown_on('elsewhere'), False, 'unknown places stay silent')

t = N.bring_in_task('beta', 'one', ['abcdef1234567'])
eq((L.branch_of(t), 'abcdef1234' in t, 'gate' in t), ('beta', True, True), 'bring in one targets the branch, names the commit')
t = N.bring_in_task('beta', 'pick', ['a1', 'b2'])
eq(('a1, b2' in t, L.branch_of(t)), (True, 'beta'), 'bring in a pick lists commits in order')
t = N.bring_in_task('beta', 'all', [], main='trunk')
eq(('merge trunk' in t, L.branch_of(t)), (True, 'beta'), 'bring in all merges main')
raises(lambda: N.bring_in_task('beta', 'one', []), 'one needs exactly one commit')
raises(lambda: N.bring_in_task('beta', 'pick', []), 'pick needs commits')
raises(lambda: N.bring_in_task('beta', 'some', ['a']), 'unknown way refused')
raises(lambda: N.bring_in_task('Bad', 'all', []), 'bad branch name refused')

eq(N.Notice('beta', 'main').text(), '', 'no notice when main has not moved')

with tempfile.TemporaryDirectory() as d:
    def g(*a):
        subprocess.run(['git', *a], cwd=d, check=True, capture_output=True)
    g('init', '-q', '-b', 'main')
    g('config', 'user.email', 't@t')
    g('config', 'user.name', 't')
    g('commit', '-q', '--allow-empty', '-m', 'start')
    L.create(Path(d), 'beta', 'main')
    eq(N.notice_for(Path(d), 'beta', 'main').moved, False, 'a fresh branch is not behind')
    g('commit', '-q', '--allow-empty', '-m', 'one')
    g('commit', '-q', '--allow-empty', '-m', 'two')
    n = N.notice_for(Path(d), 'beta', 'main')
    eq([s for _, s in n.commits], ['one', 'two'], 'main commits the branch lacks, oldest first')
    eq(n.text(), 'main has moved: 2 commits not on this branch yet.', 'the notice text')

sys.exit(1 if fails else 0)

# F738: the notice as drawn on the branch's tab
h = N.html(N.Notice('beta', 'main', [('a' * 40, 'one'), ('b' * 40, 'two')]))
eq(('branch yet' in h, 'lane yet' in h, h.count('<button'), 'btn acc' in h), (True, False, 3, True), 'notice html: words and buttons')
eq(N.html(N.Notice('beta', 'main')), '', 'no html when main has not moved')
