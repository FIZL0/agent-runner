#!/usr/bin/env python3
"""B97: `upgrade_argv` picks the upgrade command by where agent_runner itself lives, not by sys.prefix.

    python3 tests/test_watch.py        (no network; a temp folder; well under a second)

A wrapper (openmx's ./kit) runs the system python3 with uv's site-packages on sys.path: sys.prefix is /usr,
and the old test fell through to `git -C …/site-packages pull`, which fails with exit 128. Now a clone (a .git
beside agent_runner/) pulls, a pipx install upgrades with pipx, and any other install with uv tool, wherever
UV_TOOL_DIR put it.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import watch as W  # noqa: E402
from agent_runner import watch_upgrade as WU, watch_usage as WUS  # noqa: E402

UV = ['uv', 'tool', 'upgrade', 'agent-runner']


def make(root: Path, rel: str, git: bool = False) -> Path:
    """agent_runner/watch.py at `rel` under `root`, with a .git beside agent_runner/ when `git`."""
    f = root / rel / 'agent_runner' / 'watch.py'
    f.parent.mkdir(parents=True)
    f.write_text('', encoding='utf-8')
    if git:
        (root / rel / '.git').mkdir()
    return f


def test_by_file() -> None:
    real = sys.prefix
    sys.prefix = '/usr'  # the wrapper: system python3, whatever site-packages it put on sys.path
    try:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uv = make(root, '.local/share/uv/tools/agent-runner/lib/python3.13/site-packages')
            moved = make(root, 'tools/agent-runner/lib/python3.13/site-packages')
            pipx = make(root, '.local/share/pipx/venvs/agent-runner/lib/python3.13/site-packages')
            clone = make(root, 'repos/uv/agent-runner', git=True)
            eq(W.upgrade_argv(uv), UV, 'uv tool install under a wrapper')
            eq(W.upgrade_argv(moved), UV, 'uv tool install under UV_TOOL_DIR, no uv in its path')
            eq(W.upgrade_argv(pipx), ['pipx', 'upgrade', 'agent-runner'], 'pipx install under a wrapper')
            eq(W.upgrade_argv(clone), ['git', '-C', str((root / 'repos/uv/agent-runner').resolve()), 'pull', '-q',
                                       '--ff-only'], 'a clone pulls in its own root, even under a folder named uv')
    finally:
        sys.prefix = real
    here = Path(W.__file__).resolve().parents[1]
    if (here / '.git').exists():
        eq(W.upgrade_argv()[:3], ['git', '-C', str(here)], 'this checkout pulls in itself')
    check(W.upgrade_argv()[0] != 'git' or 'site-packages' not in W.upgrade_argv()[2], 'never a pull in site-packages')


def test_breaking() -> None:
    """C28: 0.60.0 dropped tmux, so a run below it never restarts (or auto-upgrades) onto 0.60+."""
    eq(W.breaking('0.59.3', '0.60.0'), True, '0.59 -> 0.60 refused: its tmux sessions cannot be adopted')
    eq(W.breaking('0.41.0', '0.62.1'), True, 'from further back across 0.60 too')
    eq(W.breaking('0.60.0', '0.61.0'), False, '0.60 -> 0.61 restarts by itself')
    eq(W.breaking('0.58.0', '0.59.1'), False, '0.58 -> 0.59 restarts by itself')
    eq(W.breaking('0.61.0', '1.0.0'), True, 'a major version still breaks')
    eq(W.auto_upgrade_due('0.60.0', '0.59.0', '0.59.0', False, ''), False, 'no auto upgrade from 0.59 onto 0.60')
    eq(W.auto_upgrade_due('0.61.0', '0.60.0', '0.60.0', False, ''), True, 'auto upgrade from 0.60 onto 0.61')


def test_claude_login() -> None:
    """F126: an ending, ended or missing Claude login, from a fake credentials file."""
    from agent_runner import status as R, ui_model as U, watch_usage as WU
    now, day = 1_800_000_000.0, 86400
    off = ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_BASE_URL', 'CLAUDE_CODE_OAUTH_TOKEN',
           'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX', 'CLAUDE_CODE_USE_FOUNDRY')
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': d}), \
            mock.patch.object(sys, 'platform', 'linux'), \
            mock.patch('agent_runner.state.C', mock.Mock(run={'agent': 'claude'}, pr=None)):
        for k in off:
            os.environ.pop(k, None)
        f = Path(d) / '.credentials.json'

        def given(left: float | None, **kw) -> str:
            o = {'accessToken': 'a', 'refreshToken': 'r', 'expiresAt': (now - day) * 1000, **kw}
            if left is not None:
                o['refreshTokenExpiresAt'] = int((now + left) * 1000)
            f.write_text(json.dumps({'claudeAiOauth': o}), encoding='utf-8')
            return W.claude_login(now)

        none = 'No Claude login: log in'
        eq(W.claude_login(now), none, 'no file')
        eq(given(7 * day), '', 'far away, the access token past: nothing')
        eq(given(3 * day), '', '3 days: not under 3 days')
        eq(given(3 * day - 1), 'Claude login expires in 2 days: log in again', 'under 3 days')
        eq(given(1.5 * day), 'Claude login expires in 1 day: log in again', 'one day')
        eq(given(5 * 3600), 'Claude login expires in 5 hours: log in again', 'hours')
        eq(given(60), 'Claude login expires in under 1 hour: log in again', 'minutes')
        eq(given(0), 'Claude login has expired: log in again', 'now')
        eq(given(-day), 'Claude login has expired: log in again', 'past')
        eq(given(None), '', 'no refreshTokenExpiresAt: cannot tell')
        eq(given(7 * day, refreshToken=''), none, 'no token')
        for bad in ('{}', 'null', 'no json', '{"claudeAiOauth": null}'):
            f.write_text(bad, encoding='utf-8')
            eq(W.claude_login(now), none, f'missing: {bad}')
        with mock.patch.object(sys, 'platform', 'darwin'):
            f.unlink()
            eq(W.claude_login(now), '', 'macOS: in the Keychain')

        given(-day)
        for k in ('ANTHROPIC_API_KEY', 'CLAUDE_CODE_OAUTH_TOKEN'):
            with mock.patch.dict(os.environ, {k: 'x'}):
                eq(W.claude_login(now), '', f'{k}: no login to renew')
        eq(W.claude_login(now, agent='other'), '', 'another agent')
        (Path(d) / 'settings.json').write_text('{"apiKeyHelper": "key"}', encoding='utf-8')
        eq(W.claude_login(now), '', 'an apiKeyHelper')
        (Path(d) / 'settings.json').unlink()

        with mock.patch.object(W.time, 'time', lambda: now), \
                mock.patch('agent_runner.state.C', mock.Mock(run={'agent': 'claude'}, root=Path(d), notes=lambda n='': Path(d) / n)):  # watch_usage reads state.C
            line = W.claude_login_line()
            eq(line, 'Claude login has expired: log in again (claude auth login)', 'the line names the command')
            with mock.patch.object(U, 'no_settings', lambda **kw: ''), \
                    mock.patch.object(U, 'unpushed_line', lambda: ''):
                check(line in U.status_rows(False, {}, ''), 'the TUI status pane has it')
                given(7 * day)
                check(not any('login' in x for x in U.status_rows(False, {}, '')), 'far away: no line')
            eq(W.claude_login_line(), '', 'far away: nothing for status')
        with mock.patch.object(R, 'no_gate_line', lambda: ''), mock.patch.object(R.pitch, 'waiting_line', lambda: ''), \
                mock.patch('agent_runner.control_held.lines', lambda: []):
            eq(R.status_text(False, {}, [], {}, 0.0, login=line), f'no run is up\n{line}', 'status has it')


def test_upgrade_at_start() -> None:
    """F594: the run upgrades and restarts before its first tick when a newer release is due, and starts
    at once when the check fails (offline) or the release is not due."""
    from agent_runner import __version__
    newer = '.'.join(map(str, WU.vtuple(__version__)[:-1] + (WU.vtuple(__version__)[-1] + 1,)))
    did = []

    def up():
        did.append('upgrade')
        WU.UPGRADED[0] = True
        return True
    with mock.patch.object(WU, 'upgrade', up), mock.patch.object(WU, 'restart_run', lambda: did.append('restart')), \
            mock.patch.object(WU, 'installed_version', lambda: __version__), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(WU.plat, 'WINDOWS', False), mock.patch.object(WU, 'AUTO_TRIED', ['']), \
            mock.patch.object(WU, 'UPGRADED', [False]):
        with mock.patch.object(WU, 'latest_release', lambda: None):
            eq(WU.upgrade_at_start(True), False, 'offline: start at once')
        with mock.patch.object(WU, 'latest_release', lambda: __version__):
            eq(WU.upgrade_at_start(True), False, 'the latest already: start at once')
        with mock.patch.object(WU, 'latest_release', lambda: newer):
            eq(WU.upgrade_at_start(False), False, 'auto_upgrade off: start at once')
            eq(did, [], 'nothing upgraded yet')
            eq(WU.upgrade_at_start(True), True, 'a newer release: upgraded first')
            eq(did, ['upgrade', 'restart'], 'upgrade, then restart, before the first tick')
    with mock.patch('urllib.request.urlopen', side_effect=OSError('offline')):
        eq(WU.latest_release(), None, 'the check fails: no version')


def test_windows_exe_upgrade() -> None:
    """B960: on Windows the running exe is renamed before the upgrade, restored when it fails, and a
    stale .old is deleted on the next start."""
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / 'agent-runner.exe'
        old = Path(d) / 'agent-runner.exe.old'
        exe.write_text('v1')
        seen = []

        def run(argv, **kw):
            seen.append((exe.exists(), old.exists()))
            return subprocess.CompletedProcess(argv, run.code, '', 'os error 32')
        run.code = 1
        with mock.patch.object(WU, '_on_windows', lambda: True), mock.patch.object(WU.shutil, 'which', lambda n: str(exe)), \
                mock.patch.object(WU, 'upgrade_argv', lambda: ['uv', 'tool', 'upgrade', 'agent-runner']), \
                mock.patch.object(WU, 'uv_tool_dir', lambda: None), \
                mock.patch.object(WU.sp, 'run', run), mock.patch.object(WU, 'log', lambda *a: None):
            eq(WU.upgrade(), False, 'the upgrade fails')
            eq(seen, [(False, True)], 'renamed to .old before the upgrade ran')
            check(exe.read_text() == 'v1' and not old.exists(), 'restored on failure')
            old.write_text('stale')
            WU.clear_old_exe()
            check(not old.exists() and exe.exists(), 'a stale .old is deleted on start')


def test_windows_tool_dir_upgrade() -> None:
    """B982: on Windows the uv tool folder is renamed aside, uv installs fresh, the folder comes back when
    that fails, the locked file is logged, and a stale .old folder is cleared on the next start."""
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        tool = Path(d) / 'agent-runner'
        old = Path(d) / 'agent-runner.old'
        tool.mkdir()
        (tool / 'python.exe').write_text('v1')
        (tool / 'uv-receipt.toml').write_text('requirements = [{ name = "agent-runner", git = "https://x/a.git" }]\n')
        seen, logs = [], []

        def run(argv, **kw):
            seen.append((argv, tool.exists(), old.exists()))
            if run.code == 0:
                tool.mkdir()
            else:
                tool.mkdir()
                (tool / 'half').write_text('')
            return subprocess.CompletedProcess(argv, run.code, '', "error: failed to remove `C:\\t\\python.exe`: os error 32")
        with mock.patch.object(WU, '_on_windows', lambda: True), mock.patch.object(WU, 'uv_tool_dir', lambda: tool), \
                mock.patch.object(WU, 'running_exe', lambda: None), \
                mock.patch.object(WU, 'upgrade_argv', lambda: ['uv', 'tool', 'upgrade', 'agent-runner']), \
                mock.patch.object(WU.sp, 'run', run), mock.patch.object(WU, 'log', logs.append):
            run.code = 1
            eq(WU.upgrade(), False, 'the install fails')
            eq(seen[0], (['uv', 'tool', 'install', '--force', 'agent-runner @ git+https://x/a.git'], False, True),
               'moved aside before a fresh install from the receipt')
            check((tool / 'python.exe').read_text() == 'v1' and not (tool / 'half').exists() and not old.exists(),
                  'restored on failure')
            check(any('C:\\t\\python.exe' in m for m in logs), 'the locked file is logged')
            with mock.patch.object(WU.sp, 'run', side_effect=subprocess.TimeoutExpired('uv', 300)):
                eq(WU.upgrade(), False, 'the install times out')
            check((tool / 'python.exe').read_text() == 'v1' and not old.exists(), 'restored after a timeout')
            (Path(d) / 'agent-runner.old').mkdir()
            run.code = 0
            WU.upgrade()
            check(old.is_dir() and tool.is_dir(), 'on success the old folder stays aside')
            WU.clear_old_tool_dir()
            check(not old.exists() and tool.exists(), 'a stale .old folder is cleared on start')




def test_update_notice_once() -> None:
    """F635: a newer LATEST sets the status line and pushes once per version, across restarts too."""
    from agent_runner import web_push
    with tempfile.TemporaryDirectory() as d:
        sent = []
        said = [""]
        resp = mock.Mock()
        resp.read.return_value = b"__version__ = '999.0.0'\n"
        with mock.patch('urllib.request.urlopen', lambda *a, **k: resp), \
                mock.patch.object(WU, 'C', mock.Mock(notes=lambda name='': Path(d) / name)), \
                mock.patch.object(WU, 'banner', lambda *a, **k: None), \
                mock.patch.object(web_push, 'notify', lambda line, paths: sent.append(line)), \
                mock.patch.object(W, 'stopping', lambda: False), mock.patch.object(W, 'LATEST_SAID', said), \
                mock.patch.object(WU, 'LATEST_SAID', said):
            WU.update_notice()
            check('agent-runner 999.0.0 is out' in W.state_line(), 'the status line says it')
            WU.update_notice()
            WU.LATEST_SAID[0] = ''  # a restarted run
            WU.update_notice()
            eq(len(sent), 1, 'one push per version')


def test_windows_restart_hands_over() -> None:
    """F638: on Windows a due upgrade runs, and the restart starts a new run process that waits for run.lock, then
    this one ends; the run page is handed to the page-only process (it stays up) and the control server ends."""
    import os
    from agent_runner import __version__
    newer = '.'.join(map(str, WU.vtuple(__version__)[:-1] + (WU.vtuple(__version__)[-1] + 1,)))
    eq(WU.auto_upgrade_due(newer, __version__, __version__, False, ''), True, 'Windows: a due upgrade runs')
    did = []
    with mock.patch.object(WU.plat, 'WINDOWS', True), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(WU, 'restart_run', lambda: did.append('restart')), mock.patch.object(WU, 'RESTART', [True]), \
            mock.patch.object(WU, 'state_line', lambda: ''):
        WU.restart_if_upgraded()
    eq(did, ['restart'], 'Windows: a restart asked of the run happens')
    started, ended, pages, left = [], [], [], []
    from agent_runner import control, teardown
    # call it straight, with a mocked Popen and exit
    with mock.patch.object(WU.plat, 'WINDOWS', True), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(control, 'control_server_live', lambda: 4321), \
            mock.patch.object(WU.plat, 'terminate', ended.append), \
            mock.patch.object(teardown, 'close_page', lambda keep, *a: pages.append(keep)), \
            mock.patch.object(WU.plat, 'alive', lambda p: p == os.getpid()), mock.patch.dict(os.environ, {}):
        WU.hand_over_run(lambda argv, env: started.append((argv, env)), left.append)
        eq(len(started), 1, 'a new run process is started')
        eq(started[0][0], list(sys.orig_argv), 'with the same argv')
        eq(started[0][1].get(WU.HANDOVER_ENV), str(os.getpid()), 'it knows which run hands over')
        eq(ended, [4321], 'the control server ends, so the new run starts it on the new code')
        eq(pages, [True], 'the run page stays up, served by the page-only process')
        eq(left, [0], 'then this run ends, letting go of run.lock')
        with mock.patch.dict(os.environ, {WU.HANDOVER_ENV: str(os.getpid())}):
            eq(WU.handing_over(), True, 'the new process waits for run.lock while the old one is up')
            calls = []
            with mock.patch.object(teardown.plat, 'lock', lambda f: calls.append(1) or (object() if len(calls) > 2 else None)), \
                    mock.patch.object(teardown.time, 'sleep', lambda s: None), \
                    mock.patch.object(teardown.S, 'C', mock.Mock(notes=lambda n: Path(n))), \
                    mock.patch.object(teardown, 'stopping', lambda: False), \
                    mock.patch.object(teardown, 'last_event_stopped', lambda: False):
                check(teardown.wait_last_run(5) is not None, 'and takes it once the old one lets go')
        with mock.patch.dict(os.environ, {WU.HANDOVER_ENV: '999999999'}):
            eq(WU.handing_over(), False, 'no wait once the old run is gone')

        def fail(argv, env):
            raise OSError('no')
        left.clear()
        WU.hand_over_run(fail, left.append)
        eq(left, [], 'a new run that cannot start: this one goes on')


def test_linux_restart_keeps_page() -> None:
    """B1231: a restart on changed code (exec, not Windows) hands the run page to the page-only process first, so the
    page and its chats stay connected while the new code starts, instead of losing them until the new run serves."""
    from agent_runner import teardown
    order = []
    with mock.patch.object(WU.plat, 'WINDOWS', False), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(teardown, 'close_page', lambda keep, *a: order.append(('page', keep))), \
            mock.patch.object(WU.os, 'execv', lambda *a: order.append(('exec',))), \
            mock.patch.object(WU, 'stopping', lambda: False), mock.patch.dict(WU.os.environ, {}):
        WU.restart_run()
    eq(order, [('page', True), ('exec',)], 'the page is handed over before the exec')


def test_stalled_busy_tool():
    """B1096: a tool that keeps burning CPU for 70 min (mocked clock) is not stalled; an idle one is."""
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (0, 0))
        for name, burn, want in (('busy', 1.0, False), ('idle', 0.0, True)):
            clock, cpu = [0.0], [0.0]
            sid = 'sid-' + name
            with mock.patch.object(W, 'transcript', lambda s: str(t)), \
                    mock.patch.object(W, 'transcript_drift', lambda s: False), \
                    mock.patch.object(W.plat, 'children', lambda p: [99]), \
                    mock.patch.object(W, 'tree_cpu', lambda p: cpu[0], create=True), \
                    mock.patch.object(W, 'tree_out', lambda p: None), \
                    mock.patch.object(W.time, 'time', lambda: clock[0]):
                why = None
                for m in range(0, 71):
                    clock[0] = m * 60.0
                    cpu[0] += burn * 60
                    why = W.stalled(1, sid, 1200)
                    if why:
                        break
            eq(bool(why), want, f'a {name} tool past 70 min: stalled={want} ({why})')


def test_stalled_output_growth():
    """T100: a tool with no CPU but growing output (a remote build it waits on) is not stalled; one with neither is."""
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (0, 0))
        for name, grow, want in (('writing', 100, False), ('silent', 0, True)):
            clock, out = [0.0], [0]
            sid = 'sid-out-' + name
            with mock.patch.object(W, 'transcript', lambda s: str(t)), \
                    mock.patch.object(W, 'transcript_drift', lambda s: False), \
                    mock.patch.object(W.plat, 'children', lambda p: [99]), \
                    mock.patch.object(W, 'tree_cpu', lambda p: 5.0), \
                    mock.patch.object(W, 'tree_out', lambda p: out[0]), \
                    mock.patch.object(W.time, 'time', lambda: clock[0]):
                why = None
                for m in range(0, 71):
                    clock[0] = m * 60.0
                    out[0] += grow
                    why = W.stalled(1, sid, 1200)
                    if why:
                        break
            eq(bool(why), want, f'a {name} tool past 70 min: stalled={want} ({why})')
    eq(isinstance(W.tree_out(os.getpid()), (int, type(None))), True, 'tree_out reads this process')


def test_stalled_real_io_tool():
    """T116: real processes, real /proc: a session whose tool sleeps between writes (I/O-bound, ~no CPU) is not
    stalled past the limit; one whose tool only sleeps is. Linux only (tree_out reads /proc/<pid>/io)."""
    import subprocess
    import time as _t
    if not os.path.exists(f'/proc/{os.getpid()}/io'):
        print('  (skipped: no /proc/<pid>/io here)')
        return
    loop = 'import sys,time\nfor i in range(400):\n    sys.stdout.write("x"*200+"\\n"); sys.stdout.flush(); time.sleep(0.25)\n'
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (0, 0))
        for name, code, want in (('writing', loop, False), ('silent', 'import time; time.sleep(100)', True)):
            # the session: a shell whose child is the long tool, its output going to a file
            sess = subprocess.Popen(['sh', '-c', f'{sys.executable} -c \'{code}\' > {d}/{name}.out; sleep 100'])
            try:
                _t.sleep(0.5)
                with mock.patch.object(W, 'transcript', lambda s: str(t)), \
                        mock.patch.object(W, 'transcript_drift', lambda s: False):
                    why, end = None, _t.time() + 8
                    while _t.time() < end and not why:
                        why = W.stalled(sess.pid, 'sid-real-' + name, 3)
                        _t.sleep(1)
                eq(bool(why), want, f'a real {name} tool past the 3 s limit: stalled={want} ({why})')
            finally:
                for c in W.plat.children(sess.pid):
                    try:
                        os.kill(c, 9)
                    except OSError:
                        pass
                sess.kill()
                sess.wait()


def test_memory_guard_gate_and_two_runs():
    """B1304a: a merge gate's process is never the one ended for low memory, another project's AGENT_RUNNER=1
    process is not this run's, and one guard per machine acts on a shortage."""
    import subprocess
    import time as _t
    import types
    from agent_runner import state, watch_mem as WM
    G = WM.GB
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        home, root, other = t / 'runs' / 'p', t / 'p', t / 'q'
        for d in (home / 'merge', home / 's1', root, other):
            d.mkdir(parents=True)
        cfg = types.SimpleNamespace(run={'proc_max_gb': 'auto', 'min_free_mem_gb': 4}, root=root)
        with mock.patch.object(state, 'SLOTS_DIR', home), mock.patch.object(state, 'C', cfg):
            base = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_RUNNER')}
            sleep = lambda env, cwd: subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                                                      env={**base, **env}, cwd=str(cwd))
            gate, slot, theirs = sleep({}, home / 'merge'), sleep({}, home / 's1'), sleep({'AGENT_RUNNER': '1'}, other)
            try:
                _t.sleep(0.5)
                procs = WM.runner_procs()
                found = {p for p, _, _ in procs}
                check({gate.pid, slot.pid} <= found, "the run's gate and slot processes are its own")
                check(theirs.pid not in found, "another project's AGENT_RUNNER=1 process is not this run's")
                eq(WM.gate_pids(procs) & {gate.pid, slot.pid}, {gate.pid}, "the merge worktree's process is a gate's")
                fake = [(gate.pid, 20 * G, 'ld'), (slot.pid, 6 * G, 'cargo')]
                eq([p for p, _ in WM.mem_hogs(fake, 2 * G, 128 * G, WM.gate_pids(procs))], [slot.pid],
                   "low memory: the biggest non-gate process, never the gate's linker")
                eq(WM.mem_hogs(fake[:1], 2 * G, 128 * G, {gate.pid}), [], 'only a gate: nothing ended for low memory')
                eq([p for p, _ in WM.mem_hogs([(gate.pid, 40 * G, 'ld')], 60 * G, 128 * G, {gate.pid})], [gate.pid],
                   'a gate past proc_max_gb is still ended')
            finally:
                for p in (gate, slot, theirs):
                    p.kill()
                    p.wait()
        b = t / 'budget'
        eq(WM.shortage_turn(b, 1000.0), True, 'the first run to see a shortage acts')
        eq(WM.shortage_turn(b, 1005.0), False, 'a second run seeing the same shortage does not')
        eq(WM.shortage_turn(b, 1000.0 + WM.SHORTAGE_GAP + 1), True, 'once the gap is past, a guard acts again')


if __name__ == '__main__':
    sys.exit(report([test_memory_guard_gate_and_two_runs, test_stalled_real_io_tool, test_stalled_busy_tool, test_stalled_output_growth, test_by_file, test_breaking, test_claude_login, test_upgrade_at_start, test_windows_restart_hands_over, test_linux_restart_keeps_page,
                     test_windows_exe_upgrade, test_windows_tool_dir_upgrade, test_update_notice_once]))
