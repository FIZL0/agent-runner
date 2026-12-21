"""F824b: an (app use) task's session gets the app-use brief."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import brief_app_user as B  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


raw = {'app_user': {'start': 'make run', 'input': 'xdotool type', 'shot': 'grim out.png', 'stop': 'make stop',
                    'off_limits': ['sending mail']}}
with tempfile.TemporaryDirectory() as d:
    todo = Path(d) / 'TODO.md'
    todo.write_text('- [ ] **F1** (app use) use the app at commit abc1234 like a person\n- [ ] **F2** plain task\n')
    b = B.for_task('F1', todo, raw)
    for part in ('make run', 'xdotool type', 'grim out.png', 'make stop', 'sending mail', 'expected', 'usable',
                 'reproduce', 'plan already has', 'at most 5', '--pri later', 'crash', 'data loss', 'leak',
                 'commit abc1234'):
        check(f'brief has {part!r}', part in b)
    check('plain task gets nothing', B.for_task('F2', todo, raw) == '')
    check('missing task gets nothing', B.for_task('F9', todo, raw) == '')
    check('no block: says so', '[app_user]' in B.for_task('F1', todo, {}))
sys.exit(1 if fails else 0)
