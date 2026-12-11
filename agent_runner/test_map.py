"""Tests picked by changed files: which tests/test_*.py suites cover a change.

A suite covers a module when it imports it, directly or through the modules
it imports. Page parts (page/*, web_page.html) map to the test_web_* suites.
Config, runner.toml, the test helpers or any file we cannot place pick the
full gate. full_gate_due says when a run should run the whole gate anyway.
"""
from __future__ import annotations

import ast
from pathlib import Path

PKG = 'agent_runner'
FULL_GATE_EVERY = 10  # default for [run] full_gate_every
# Files whose change can reach any suite: always the whole gate.
FULL_GATE_FILES = {'agent_runner/config.py', 'runner.toml', 'tests/_check.py',
                   'tests/_web.py', 'agent_runner/__init__.py'}
# Files no suite needs: picking none for them is right.
NO_TESTS_PREFIXES = ('journal/', 'docs/', 'plan/')
NO_TESTS_FILES = {'CHANGELOG.md', 'README.md', 'AGENTS.md', 'GLOSSARY.md'}


def _imports(path: Path, own: str | None = None) -> set[str]:
    """agent_runner module names a Python file imports."""
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return set()
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                parts = a.name.split('.')
                if parts[0] == PKG and len(parts) > 1:
                    out.add(parts[1])
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ''
            if node.level:  # relative, inside the package
                base = mod
            elif mod == PKG or mod.startswith(PKG + '.'):
                base = mod[len(PKG) + 1:]
            else:
                continue
            if base:
                out.add(base.split('.')[0])
            else:
                out.update(a.name for a in node.names)
    out.discard(own or '')
    return out


def module_graph(root: Path) -> dict[str, set[str]]:
    pkg = root / PKG
    return {p.stem: _imports(p, p.stem) for p in sorted(pkg.glob('*.py'))}


def suites(root: Path) -> list[str]:
    return sorted(p.name for p in (root / 'tests').glob('test_*.py'))


def _reach(start: set[str], graph: dict[str, set[str]]) -> set[str]:
    seen: set[str] = set()
    todo = list(start)
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        seen.add(m)
        todo.extend(graph.get(m, ()))
    return seen


def coverage(root: Path) -> dict[str, set[str]]:
    """Suite name -> every agent_runner module it reaches."""
    graph = module_graph(root)
    return {s: _reach(_imports(root / 'tests' / s), graph) for s in suites(root)}


def pick(root: Path | str, changed: list[str]) -> tuple[list[str], bool]:
    """(suites to run, full gate?) for the changed paths (relative to root)."""
    root = Path(root)
    every = suites(root)
    cov = coverage(root)
    picked: set[str] = set()
    for f in changed:
        f = f.replace('\\', '/')
        if f.startswith('./'):
            f = f[2:]
        if f in FULL_GATE_FILES:
            return every, True
        if f in NO_TESTS_FILES or f.startswith(NO_TESTS_PREFIXES):
            continue
        name = f.rsplit('/', 1)[-1]
        if f.startswith('tests/'):
            if name.startswith('test_') and name.endswith('.py'):
                picked.add(name)
                continue
            return every, True  # a helper or fixture we cannot place
        if f.startswith(PKG + '/page/') or f == PKG + '/web_page.html':
            picked.update(s for s in every if s.startswith('test_web'))
            continue
        if f.startswith(PKG + '/') and f.count('/') == 1 and name.endswith('.py'):
            mod = name[:-3]
            hit = {s for s, mods in cov.items() if mod in mods}
            if not hit and (root / f).exists():
                return every, True  # no suite reaches it: be safe
            picked.update(hit)
            continue
        return every, True
    return sorted(picked), False


def full_gate_due(merges_since_full: int, every: int | None = FULL_GATE_EVERY,
                  release: bool = False) -> bool:
    """True when this merge should run the whole gate: before a release, or
    once every `every` merges (0 or None: always)."""
    if release or not every or every <= 1:
        return True
    return merges_since_full + 1 >= every
