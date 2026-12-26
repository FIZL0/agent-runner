"""F844: `new-project` makes a project from a New project chat's plan: folder, git, runner.toml, plan, Home."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import check, eq, has, RUN, ROOT, FAILED

tmp = Path(tempfile.mkdtemp(prefix='ar-newproj-'))
os.environ['AGENT_RUNNER_HOME_CONFIG'] = str(tmp / 'homecfg')
from agent_runner import new_project as N, home as H  # noqa: E402
from agent_runner import ui_model_chat  # noqa: E402

print('[parse] a task line')
eq(N.parse_task('F: Add a login | files: a.py,b/**'), ('F', 'Add a login', 'a.py,b/**'), 'kind, text, files')
eq(N.parse_task('t: tests'), ('T', 'tests', ''), 'lower kind, no files')
for bad in ('no kind', 'X: what'):
    try:
        N.parse_task(bad)
        check(False, f'refuses {bad!r}')
    except ValueError:
        check(True, f'refuses {bad!r}')

print('[make] a bad name or an existing folder writes nothing')
eq(N.make('bad name!', [], parent=tmp)['ok'], False, 'bad name refused')
(tmp / 'taken').mkdir()
eq(N.make('taken', [], parent=tmp)['ok'], False, 'existing folder refused')
eq(N.make('x', ['Q: nope'], parent=tmp)['ok'], False, 'bad task refused')
check(not (tmp / 'x').exists(), 'nothing made for a bad task')

print('[make] the whole project, through the command as a chat runs it')
env = {k: v for k, v in os.environ.items()}
r = subprocess.run([sys.executable, str(RUN), 'new-project', 'tidy-notes', '--in', str(tmp), '--summary',
                    'A notes app', '--task', 'F: Write notes | files: app.py', '--task', 'T: Test the notes'],
                   capture_output=True, text=True, env=env, cwd=str(tmp))
eq(r.returncode, 0, f'new-project exits 0: {r.stderr}')
root = tmp / 'tidy-notes'
has(r.stdout, r'made tidy-notes', 'it says what it made')
check((root / '.git').is_dir(), 'a git repo')
check((root / 'runner.toml').is_file(), 'runner.toml')
has((root / 'README.md').read_text(), r'A notes app', 'README has the summary')
todo = (root / 'plan' / 'TODO.md').read_text()
has(todo, r'Write notes \| files: app\.py', 'first task queued with its files')
has(todo, r'Test the notes', 'second task queued')
log = subprocess.run(['git', 'log', '--oneline'], cwd=str(root), capture_output=True, text=True).stdout
check(len(log.splitlines()) >= 3, 'the start commit and one per task')
check(root.resolve() in H.projects(), 'Runner Home lists it')

print('[chat] the run page has a New project quick ask that asks for no name')
qa = {q['key']: q for q in ui_model_chat.quick_asks()}
check('newproject' in qa, 'quick ask listed')
has(qa['newproject']['text'], r'agent-runner new-project', 'it tells Claude the command')
has(qa['newproject']['text'], r'name options', 'names come at the end')
js = (ROOT / 'agent_runner/page/090-chats_tail.js').read_text()
has(js, r'data-quick="newproject"', 'the chip is on the page')

raise SystemExit(1 if FAILED else print('\nall checks passed'))
