"""T41: scan agent_runner for POSIX-only calls (fcntl, pty, termios, os.killpg,
os.getuid, '/tmp', '/dev/null') outside a plat.WINDOWS guard.

A use counts as guarded when an enclosing `if`/conditional expression tests
WINDOWS (or sys.platform/os.name), or it sits in plat.py (the one place meant
for platform code). The uses that existed when this test was written are in
BASELINE (file -> count); a new unguarded one fails the gate: guard it with
plat.WINDOWS, move it into plat.py, or (when a caller's guard covers it)
raise the file's count here on purpose.
"""
import ast
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'agent_runner'
MODULES = {'fcntl', 'pty', 'termios'}
ATTRS = {'killpg', 'getuid', 'getgid', 'geteuid', 'setsid', 'getpgid'}
PATHS = ('/tmp', '/dev/null')

BASELINE = {
    'attach.py': 3, 'config.py': 0, 'config_hook.py': 2, 'control_misc.py': 1, 'device_page.py': 2,
    'devices.py': 1, 'merge.py': 2, 'slots.py': 4, 'tools_terminal.py': 3,
    'vitals.py': 1, 'watch.py': 2, 'gate_pool.py': 1, 'waste_stuck.py': 1, 'waste_disk.py': 1,
    'merge_health_runs.py': 1,  # B1115: a shell line for the remote host over ssh, not this machine's
    'dbus_wire.py': 1,  # B1183: D-Bus session bus auth (Linux-only tray), never run on Windows
    'sudo_steps.py': 1,  # B1205: F797's askpass shell text ('</dev/null'), run by sh for sudo, never on Windows
    'outcome_limits.py': 1,  # B1247: T211's version check, a shell line run on the remote host over ssh
    'spare.py': 1,  # F823a: fcntl import behind an ImportError fallback (no lock on Windows)
    'reaper.py': 2,  # B1368: end_group's killpg, behind an early return off Linux (the scan sees only if-guards)
}


def _is_guard(test):
    src = ast.dump(test)
    return any(w in src for w in ("'WINDOWS'", "'platform'", "attr='name'"))


def _hits(tree):
    out = []

    def visit(node, guarded):
        if isinstance(node, (ast.If, ast.IfExp)) and _is_guard(node.test):
            guarded = True
        bad = False
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or '']
            bad = any(n.split('.')[0] in MODULES for n in names)
        elif isinstance(node, ast.Attribute) and node.attr in ATTRS \
                and isinstance(node.value, ast.Name) and node.value.id == 'os':
            bad = True
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and any(p in node.value for p in PATHS):
            bad = not isinstance(getattr(node, '_parent', None), ast.Expr)  # not a docstring
        if bad and not guarded:
            out.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            child._parent = node
            visit(child, guarded)

    visit(tree, False)
    return out


def scan():
    found = {}
    for f in sorted(ROOT.rglob('*.py')):
        rel = f.relative_to(ROOT).as_posix()
        if rel == 'plat.py':
            continue
        lines = _hits(ast.parse(f.read_text(encoding='utf-8')))
        if lines:
            found[rel] = lines
    return found


def test_no_new_unguarded_posix_calls():
    found = scan()
    errs = []
    for rel, lines in found.items():
        allowed = BASELINE.get(rel, 0)
        if len(lines) > allowed:
            errs.append(f'{rel}: {len(lines)} unguarded POSIX-only uses (allowed {allowed}) '
                        f'at lines {lines}')
    assert not errs, 'guard these with plat.WINDOWS or move them to plat.py:\n' + '\n'.join(errs)


def test_detects_unguarded_and_skips_guarded():
    bad = ast.parse("import fcntl\nos.killpg(1, 9)\nx = '/dev/null'\n")
    assert len(_hits(bad)) == 3
    good = ast.parse("if not plat.WINDOWS:\n    import fcntl\n    os.killpg(1, 9)\n"
                     "d = None if plat.WINDOWS else '/tmp'\n")
    assert _hits(good) == []


if __name__ == '__main__':
    print(scan())
    test_detects_unguarded_and_skips_guarded()
    test_no_new_unguarded_posix_calls()
    print('ok')
