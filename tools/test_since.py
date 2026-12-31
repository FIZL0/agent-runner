#!/usr/bin/env python3
"""The merge gate on what changed: run only the tests/test_*.py suites that cover the files changed since BASE.

usage: python3 tools/test_since.py BASE [--list]

A changed tests/test_*.py runs itself; a changed module runs the suites named after it or that name it
(an import or its file name); a shared core file, or a file no suite names, runs the whole suite.
--list prints the suites it would run (or ALL) and runs nothing.
"""
import os
import re
import subprocess
import sys

# Files every suite leans on: a change here runs everything.
CORE = {'agent_runner/config.py', 'agent_runner/config_settings.py', 'agent_runner/__init__.py',
        'agent_runner/__main__.py', 'agent_runner/cli.py', 'run', 'runner.toml', 'tools/test_since.py'}
CORE_PREFIXES = ('tests/_',)
# Files no suite runs: a change here needs no suite of its own.
NO_SUITE_PREFIXES = ('plan/', 'CHANGELOG.md', '.runner/', 'journal/', 'release-notes/')
# B1099: a change that only moves a version line (a release's bump) needs no suite either.
VERSION_LINE = re.compile(r'^[-+]\s*__version__\s*=\s*[\'"][^\'"]*[\'"]\s*$')


def changed(base, root):
    out = subprocess.run(['git', 'diff', '--name-only', f'{base}...HEAD'], cwd=root,
                         capture_output=True, text=True)
    if out.returncode:
        return None
    return [l.strip() for l in out.stdout.splitlines() if l.strip() and not version_only(base, root, l.strip())]


def version_only(base, root, path):
    """B1099: whether `path`'s diff since `base` changes nothing but its `__version__ = "..."` line."""
    if not path.endswith('.py'):
        return False
    out = subprocess.run(['git', 'diff', '-U0', f'{base}...HEAD', '--', path], cwd=root, capture_output=True, text=True)
    lines = [l for l in out.stdout.splitlines() if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    return not out.returncode and bool(lines) and all(VERSION_LINE.match(l) for l in lines)


def suites(root):
    d = os.path.join(root, 'tests')
    return sorted(f'tests/{n}' for n in os.listdir(d) if n.startswith('test_') and n.endswith('.py'))


def pick(files, root):
    """The suites to run for `files`, or None for all of them."""
    all_suites = suites(root)
    texts = {}
    for s in all_suites:
        with open(os.path.join(root, s), encoding='utf-8', errors='replace') as f:
            texts[s] = f.read()
    chosen = set()
    for path in files:
        if path in CORE or path.startswith(CORE_PREFIXES):
            return None
        if path.startswith('tests/'):
            if path in texts:
                chosen.add(path)
                continue
            if not os.path.exists(os.path.join(root, path)):
                continue  # a removed suite
            return None  # a fixture or helper some suites read
        if path.startswith(NO_SUITE_PREFIXES):
            continue
        base = os.path.basename(path)
        stem = base[:-3] if base.endswith('.py') else None
        hit = set()
        if stem:
            if f'tests/test_{stem}.py' in texts:
                hit.add(f'tests/test_{stem}.py')
            mod = path[:-3].replace('/', '.')
            pat = re.compile(r'(\b' + re.escape(mod) + r'\b|\bimport\s+[\w, ]*\b' + re.escape(stem) + r'\b'
                             r'|\bfrom\s+[\w.]*\s+import\s+[\w, ()]*\b' + re.escape(stem) + r'\b'
                             r'|\b' + re.escape(base) + r'\b)')
        else:
            pat = re.compile(re.escape(path) + '|' + r'\b' + re.escape(base) + r'\b')
        hit.update(s for s, t in texts.items() if pat.search(t))
        if not hit:
            return None
        chosen |= hit
    return sorted(chosen)


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        print(__doc__.strip())
        return 2
    root = os.getcwd()
    files = changed(args[0], root)
    picked = None if files is None else pick(files, root)
    run = suites(root) if picked is None else picked
    if '--list' in argv:
        print('ALL' if picked is None else '\n'.join(run))
        return 0
    print(f'test_since: {len(run)} suite(s) for {"?" if files is None else len(files)} changed file(s)'
          + (' (whole suite)' if picked is None else ''))
    for s in run:
        print(f'== {s}', flush=True)
        if subprocess.run([sys.executable, s], cwd=root).returncode:
            print(f'FAILED or timed out: {s}', flush=True)  # F889: stop here, and name the suite for the repair
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
