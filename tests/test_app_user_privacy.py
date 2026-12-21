"""Tests for agent_runner/app_user_privacy.py (F824d)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import app_user_privacy as p  # noqa: E402

fails = 0


def ok(cond, what):
    global fails
    print(('ok   ' if cond else 'FAIL ') + what)
    fails += 0 if cond else 1


with tempfile.TemporaryDirectory() as t:
    w = Path(t)
    subprocess.run(['git', 'init', '-q'], cwd=w, check=True)
    (w / '.gitignore').write_text('.runner/\n')
    d = p.shots_dir(w)
    ok(d.is_dir() and d == w / p.SHOTS, 'shots folder made under .runner')
    ok(p.ignored(w), 'git ignores the shots folder')
    (d / 'a.png').write_bytes(b'x')
    (d / 'b.png').write_bytes(b'x')
    ok(p.check_commit(w) is None, 'nothing staged: commit allowed')
    subprocess.run(['git', 'add', '-f', p.SHOTS + '/a.png'], cwd=w, check=True)
    why = p.check_commit(w)
    ok(why is not None and 'a.png' in why, 'a forced-in screenshot is refused')
    ok(p.clear(w) == 2 and not d.exists(), 'clear deletes every screenshot')
    ok(p.clear(w) == 0, 'clear with nothing left is a no-op')
    (w / '.gitignore').write_text('')
    ok(not p.ignored(w), 'an unignored folder is reported')

ok(p.refused(['src/a.py', 'docs/x.png']) == [], 'ordinary files pass')
ok(p.refused(['./.runner/app-use-shots/x.png']) == ['./.runner/app-use-shots/x.png'], './ path refused')
ok(p.refused(['notes/app-use-1.png']) == ['notes/app-use-1.png'], 'a shot copied elsewhere is refused')

seen = ['Dinner with Anna on Friday', 'OK']
rep = 'Opened the inbox; the first mail read "dinner with anna on friday". Pressed OK.'
ok(p.quotes(rep, seen) == ['Dinner with Anna on Friday'], 'quoted account content is found, short words not')
s = p.scrub(rep, seen)
ok('anna' not in s.lower() and '[account content]' in s and 'OK' in s, 'scrub replaces the quote')
ok(p.quotes('Opened the inbox.', seen) == [], 'a clean report quotes nothing')

sys.exit(1 if fails else 0)
