#!/usr/bin/env python3
"""F553: TODO comments as a task source."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import sources_todo as S  # noqa: E402
from agent_runner.issues import TaskSource  # noqa: E402

fails = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        fails.append(name)


def git(root, *a):
    return subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, check=True)


def main():
    check('tag: off', S.tag_of(False) is None and S.tag_of('') is None and S.tag_of('false') is None)
    check('tag: true', S.tag_of(True) == 'TODO(agent)')
    check('tag: own', S.tag_of('FIXME(bot)') == 'FIXME(bot)')
    got = S.parse('a.py:3:    # TODO(agent): retry on 503\nb.c:9: /* TODO(agent): free it */\nc.py:1:# TODO(agent):\n'
                  'd.py:2:# TODO(agent): retry on 503\na.py:7:    # TODO(agent): retry on 503\n', 'TODO(agent)')
    check('parse: items', [(i['file'], i['line'], i['text']) for i in got] ==
          [('a.py', 3, 'retry on 503'), ('b.c', 9, 'free it'), ('d.py', 2, 'retry on 503')])
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        git(root, 'init', '-q', '-b', 'main')
        git(root, 'config', 'user.email', 't@t')
        git(root, 'config', 'user.name', 't')
        (root / 'src').mkdir()
        (root / 'src' / 'app.py').write_text('x = 1\n# TODO(agent): retry the upload on 503\n# TODO: not ours\n')
        git(root, 'add', '.')
        git(root, 'commit', '-qm', 'one')
        (root / 'src' / 'app.py').write_text('# TODO(agent): not committed\n')  # the branch counts, not the tree
        src = S.TodoComments(root, 'main')
        check('a TaskSource', isinstance(src, TaskSource))
        items = src.new_items()
        check('new_items: from the branch', items == [{'file': 'src/app.py', 'line': 2, 'text': 'retry the upload on 503'}])
        text, long = src.file(items[0], src.trust(items[0]))
        check('trusted', src.trust(items[0]) == 'trust')
        check('line: text, place, files', text.startswith('retry the upload on 503 (TODO comment in src/app.py, line 2)')
              and text.endswith('| files: src/app.py'))
        check('long form names the place', long[0].startswith('src/app.py:2:'))
        seen = {S.key(items[0])}
        check('pending: seen is skipped', S.pending(src, seen, '') == [])
        check('pending: named by an open task',
              S.pending(src, set(), '- [ ] **F1** retry the upload on 503 (TODO comment in src/app.py, line 2)') == [])
        check('pending: same words elsewhere still filed', len(S.pending(src, set(), '- [ ] **F1** retry the upload on 503')) == 1)
        check('parse: NUL rows keep a colon in the name',
              S.parse('a:b.py\x004\x00# TODO(agent): x', 'TODO(agent)') == [{'file': 'a:b.py', 'line': 4, 'text': 'x'}])
        check('pending: new', len(S.pending(src, set(), '')) == 1)
        f = root / 'seen'
        S.write_seen(f, seen)
        check('seen: round trip', S.read_seen(f) == seen)
        check('no branch: None', S.TodoComments(root, 'nope').new_items() is None)
    if fails:
        print(f'{len(fails)} failed')
        sys.exit(1)
    print('all passed')


if __name__ == '__main__':
    main()
