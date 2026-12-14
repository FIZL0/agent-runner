"""B1148: two task branches that each add a line under Unreleased in CHANGELOG.md merge with no conflict, as the
repo's .gitattributes sets CHANGELOG.md's merge to union (both sides' lines kept)."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fails = 0


def check(ok, what):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += not ok


def git(d, *a):
    return subprocess.run(['git', *a], cwd=d, capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        git(d, 'init', '-q', '-b', 'main')
        git(d, 'config', 'user.email', 't@t')
        git(d, 'config', 'user.name', 't')
        (d / '.gitattributes').write_text((ROOT / '.gitattributes').read_text())
        (d / 'CHANGELOG.md').write_text('# Changelog\n\n## Unreleased\n\n- Fixed: old (B1)\n\n## 1.0.0\n')
        git(d, 'add', '-A')
        git(d, 'commit', '-qm', 'base')
        for t in ('A1', 'A2'):
            git(d, 'checkout', '-qb', f'task/{t}', 'main')
            f = d / 'CHANGELOG.md'
            f.write_text(f.read_text().replace('## Unreleased\n\n', f'## Unreleased\n\n- Fixed: {t} line ({t})\n'))
            git(d, 'commit', '-qam', t)
        git(d, 'checkout', '-q', 'main')
        r1 = git(d, 'merge', '-q', '--no-edit', 'task/A1')
        r2 = git(d, 'merge', '-q', '--no-edit', 'task/A2')
        check(r1.returncode == 0 and r2.returncode == 0, 'two branches that each add a CHANGELOG line both merge')
        text = (d / 'CHANGELOG.md').read_text()
        check('(A1)' in text and '(A2)' in text and '(B1)' in text, 'and both lines, and the old one, are kept')
        check('<<<<<<<' not in text, 'with no conflict markers left')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
