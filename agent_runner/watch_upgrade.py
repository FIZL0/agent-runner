"""The run's upgrade and restart: the newer-version notice, `upgrade`, the Windows and uv moves, the code
restart and the hand-over to a new run process (split out of watch.py, C94)."""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import shutil
import signal
import socket
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import claude_use, cost, gitops, plat, shared_tools
from agent_runner.config import finished_mark, runner_cmd
from agent_runner.tools import ended
from agent_runner.state import (banner, C, FORCED, forced, git, log, PAUSED, POWER, queued, READING,
    SLOTS_DIR, stopped_by, stopping)
from agent_runner.sched import open_tasks
from agent_runner.slots import entries, GB, marker_pid, MUX, sids, slot_env, SLOTS, tmp_roots, transcript
from agent_runner.slots import claude_drift, remote_off_why


def state_line() -> str:
    from agent_runner.watch import state_line as line  # watch.py imports this module: look it up when called
    return line()


LATEST = 'https://raw.githubusercontent.com/FIZL0/agent-runner/main/agent_runner/__init__.py'
VERSION = re.compile(r"""^__version__\s*=\s*['"](\d+(?:\.\d+)+)['"]""", re.M)


LATEST_SAID = ['']  # the newer version update_notice last announced: once per version
UPDATE_EVERY = 6 * 3600  # s between looks at main for a newer version


def update_watch() -> None:
    """A daemon thread for the whole run: `update_notice` at the start and every UPDATE_EVERY s."""
    while True:
        update_notice()
        time.sleep(UPDATE_EVERY)


def update_notice() -> None:
    """A green banner when main has a newer version than this one, once per version, saying how to upgrade
    (`u` when the pane reads keys). Silent when it cannot tell (offline, GitHub down, a clone ahead of main)."""
    import urllib.request
    from agent_runner import __version__
    try:
        text = urllib.request.urlopen(LATEST, timeout=5).read().decode()
        latest = VERSION.search(text)[1]
        newer = tuple(map(int, latest.split('.'))) > tuple(map(int, __version__.split('.')))
    except Exception:
        return
    if newer and latest != LATEST_SAID[0]:
        LATEST_SAID[0] = latest
        how = 'nothing, [run] auto_upgrade does it once no merge runs' if AUTO_UPGRADE[0] and \
            not breaking(__version__, latest) else 'type u + Enter in the run view' if READING[0] else \
            f'run `{" ".join(upgrade_argv()[:3]) if upgrade_argv()[0] != "git" else "git pull"}`'
        own = AUTO_UPGRADE[0] or READING[0]  # F149: off, only an upgrade asked of the run restarts it
        then = ('the run restarts on it by itself' if own and not breaking(__version__, latest)
                else 'then read CHANGELOG.md and restart the run')
        banner(f'agent-runner {latest} is out', f'this run is {__version__}. To upgrade: {how}; {then}.', '42')
        update_push(latest, __version__)


UPDATE_PUSHED = 'UPDATE_PUSHED'  # F635: the notes file naming the newer version already pushed, kept across restarts


def update_push(latest: str, have: str) -> bool:
    """F635: one push to the home screen app per newer version, even across the run's restarts. True when sent."""
    f = C.notes(UPDATE_PUSHED)
    try:
        if f.read_text(encoding='utf-8').strip() == latest:
            return False
    except OSError:
        pass
    try:
        f.write_text(latest, encoding='utf-8')
        from agent_runner import web_push
        web_push.notify(f'agent-runner {latest} is out (this run is {have}): upgrade from the run page or with `u`.',
                        [C.notes(web_push.FILE)])
    except Exception as e:  # noqa: BLE001 - a push never stops the run
        log(f'could not push the update notice ({e})')
    return True


BREAKING_MINORS = ((0, 60),)  # C28: 0.x minors a run cannot restart across (0.60.0 dropped tmux: no adopting)


def breaking(old: str, new: str) -> bool:
    """`new` is another major version, or crosses one of BREAKING_MINORS (a 0.x minor may break too,
    docs/SETUP.md#versions; most are features and the rare breaking one is listed there)."""
    if old.split('.')[0] != new.split('.')[0]:
        return True
    try:
        o, n = vtuple(old)[:2], vtuple(new)[:2]
    except ValueError:
        return False
    return any(min(o, n) < b <= max(o, n) for b in BREAKING_MINORS)


def upgrade_argv(here: str | Path = __file__) -> list[str]:
    """The command that upgrades this install: pipx, uv tool, or a pull in the clone it runs from.
    B97: told apart by where agent_runner itself lives, not sys.prefix: a wrapper (openmx's ./kit) runs the
    system python3 with uv's site-packages on sys.path, so sys.prefix is /usr and a pull ran in site-packages.
    A clone is the one with a .git beside agent_runner/; any other install is pipx (by its path) or else uv tool,
    the one the README installs with, wherever UV_TOOL_DIR put it."""
    path = Path(here).resolve()
    if (path.parents[1] / '.git').exists():
        return ['git', '-C', str(path.parents[1]), 'pull', '-q', '--ff-only']
    if 'pipx' in path.parts:
        return ['pipx', 'upgrade', 'agent-runner']
    return ['uv', 'tool', 'upgrade', 'agent-runner']


def installed_version() -> str | None:
    """The version on disk under this process, which an upgrade changes and the running code does not."""
    try:
        return VERSION.search((Path(__file__).parent / '__init__.py').read_text(encoding='utf-8'))[1]
    except (OSError, TypeError):
        return None


def _on_windows() -> bool:
    return os.name == 'nt'


def running_exe() -> Path | None:
    """B960: on Windows, the agent-runner.exe on PATH (~/.local/bin), which Windows locks while it runs."""
    if not _on_windows():
        return None
    found = shutil.which('agent-runner')
    return Path(found) if found and found.lower().endswith('.exe') else None


def clear_old_exe() -> None:
    """B960: delete an agent-runner.exe.old a past upgrade left beside the exe (it may still be locked: skipped)."""
    exe = running_exe()
    if exe:
        try:
            exe.with_name(exe.name + '.old').unlink()
        except OSError:
            pass


def _move_exe_aside() -> tuple[Path, Path] | None:
    """B960: rename the running exe to .old (Windows allows that, not overwriting it), so the upgrade can write it."""
    exe = running_exe()
    if not exe or not exe.exists():
        return None
    old = exe.with_name(exe.name + '.old')
    try:
        if old.exists():
            old.unlink()
        exe.rename(old)
    except OSError as e:
        log(f'could not move {exe} aside: {e}')
        return None
    return exe, old


def _restore_exe(moved: tuple[Path, Path] | None) -> None:
    """B960: the upgrade failed: put the renamed exe back, unless the upgrade already wrote a new one."""
    if moved and not moved[0].exists():
        try:
            moved[1].rename(moved[0])
        except OSError as e:
            log(f'could not restore {moved[0]}: {e}')


def uv_tool_dir(here: str | Path = __file__) -> Path | None:
    """B982: on Windows, the uv tool folder this install runs from (the venv holding pyvenv.cfg), whose
    python.exe and .pyd files the run's helpers keep locked."""
    if not _on_windows():
        return None
    for p in Path(here).resolve().parents:
        if (p / 'pyvenv.cfg').exists():
            return p
    return None


def _uv_install_argv(old: Path) -> list[str]:
    """B982: the fresh install after the tool folder moved aside, from the source in its uv-receipt.toml
    (a git URL with its rev, or a local folder); PyPI's agent-runner when the receipt names neither."""
    spec = 'agent-runner'
    try:
        receipt = (old / 'uv-receipt.toml').read_text(encoding='utf-8')
    except OSError:
        receipt = ''
    git = re.search(r'\bgit\s*=\s*"([^"]+)"', receipt)
    local = re.search(r'\b(?:directory|path)\s*=\s*"([^"]+)"', receipt)
    if git:
        url = git[1] if git[1].startswith('git+') else 'git+' + git[1]
        rev = re.search(r'\b(?:rev|tag|branch)\s*=\s*"([^"]+)"', receipt)
        spec = f'agent-runner @ {url}' + (f'@{rev[1]}' if rev and '@' not in url.split('://', 1)[-1] else '')
    elif local:
        spec = local[1].replace('\\\\', '\\')
    return ['uv', 'tool', 'install', '--force', spec]


def _old_tool_dirs(tool: Path) -> list[Path]:
    return sorted(tool.parent.glob(glob.escape(tool.name) + '.old*'))


def clear_old_tool_dir() -> None:
    """B982: delete the tool folders past upgrades moved aside (still locked parts stay, retried next start)."""
    tool = uv_tool_dir()
    if tool:
        for old in _old_tool_dirs(tool):
            shutil.rmtree(old, ignore_errors=True)


def _move_tool_dir_aside() -> tuple[Path, Path] | None:
    """B982: rename the uv tool folder to .old (renaming a folder in use works where overwriting its files does
    not); a half-cleared .old from before takes a numbered name instead."""
    tool = uv_tool_dir()
    if not tool or not tool.is_dir():
        return None
    clear_old_tool_dir()
    old, n = tool.with_name(tool.name + '.old'), 1
    while old.exists():
        old, n = tool.with_name(f'{tool.name}.old{n}'), n + 1
    try:
        tool.rename(old)
    except OSError as e:
        log(f'could not move {tool} aside (held: {getattr(e, "filename", "") or "unknown"}): {e}')
        return None
    return tool, old


def _restore_tool_dir(moved: tuple[Path, Path] | None) -> None:
    """B982: the upgrade failed: drop what uv half wrote and put the old tool folder back."""
    if not moved:
        return
    tool, old = moved
    try:
        if tool.exists():
            shutil.rmtree(tool)
        old.rename(tool)
    except OSError as e:
        log(f'could not restore {tool}: {e}')


def _locked_file(err: str) -> str:
    """B982: the file a Windows lock error names (os error 32 / Access is denied), for the log."""
    m = re.search(r"""(?:failed to (?:remove|rename|copy|write)[^`'"]*)?[`'"]([A-Za-z]:\\[^`'"]+)[`'"]""", err)
    return m[1] if m else ''


def upgrade() -> bool:
    """`u` in the run view, `agent-runner upgrade` or [run] auto_upgrade: run `upgrade_argv`, logged. True when it worked.
    B960: on Windows the running exe is renamed first (it is locked: os error 32) and restored on failure."""
    argv = upgrade_argv()
    log(f'upgrading: {" ".join(argv)}')
    moved = _move_exe_aside() if argv[0] != 'git' else None
    folder = _move_tool_dir_aside() if argv[:2] == ['uv', 'tool'] else None
    if folder:
        argv = _uv_install_argv(folder[1])
        log(f'moved {folder[0]} aside; installing fresh: {" ".join(argv)}')

    def undo() -> None:
        _restore_tool_dir(folder)
        _restore_exe(moved)
    try:
        p = sp.run(argv, capture_output=True, text=True, timeout=300)
    except (OSError, sp.TimeoutExpired) as e:
        log(f'the upgrade failed: {e}')
        undo()
        return False
    if p.returncode:
        err = (p.stderr or p.stdout).strip()
        log(f'the upgrade failed (exit {p.returncode}): {err[-300:]}')
        held = _locked_file(err) if _on_windows() else ''
        if held:
            log(f'the upgrade failed on a locked file: {held}')
        undo()
        return False
    from agent_runner import __version__
    new = installed_version()
    UPGRADED[0] = bool(new and new != __version__ and not breaking(__version__, new))
    log(f'upgraded to {new}; the run restarts on it' if new and new != __version__ else
        upgrade_note(__version__, Path(__file__).resolve().parents[1]))
    return True


RUN_CODE_FILE = 'agent-runner-run-code'  # B1101: in the clone's .git: the code tree the run that is up started on


def run_code(root: str | Path) -> str | None:
    """B1101: the code tree the run from clone `root` started on (this process's, else the one it wrote)."""
    if CODE['on'] and Path(root).resolve() == Path(__file__).resolve().parents[1]:
        return CODE['on']
    try:
        return (Path(root) / '.git' / RUN_CODE_FILE).read_text().strip() or None
    except OSError:
        return None


def upgrade_note(current: str, root: str | Path) -> str:
    """B1101: what an upgrade that found no newer version says: 'already the latest' only when the run is on main's
    code too; when main has merged code the run is not on yet, it says so, and the run restarts on it at the first
    tick with no merge under way (in the run process `RESTART` is set; a run that is up sees it in `watch_code`)."""
    tree, on = code_tree(root), run_code(root)
    if tree and on and tree != on and code_on_main(root):
        if CODE['on']:
            RESTART[0] = True
        return (f"the version is the latest ({current}), but main has merged code the run is not on yet: "
                f"it restarts on it once no merge is under way")
    return f'already the latest ({current})'


AUTO_UPGRADE = [True]  # [run] auto_upgrade (on by default): the run presses `u` itself when update_notice sees a newer version
AUTO_TRIED = ['']  # the version auto_upgrade last ran the upgrade for: once per version, even when it failed


def vtuple(v: str) -> tuple[int, ...]:
    return tuple(map(int, v.split('.')))


def auto_upgrade_due(latest: str, current: str, installed: str | None, merging: bool, tried: str,
                     windows: bool = False) -> bool:
    """[run] auto_upgrade: upgrade now? Only for a newer release the update check saw, not yet installed
    and not tried already, and only between merges (a merge in flight finishes first, then the next tick
    upgrades). Never across a breaking version. `windows` is kept for callers; Windows restarts by handing over (F638)."""
    try:
        newer = bool(latest) and vtuple(latest) > vtuple(current)
        on_disk = bool(installed) and vtuple(installed) >= vtuple(latest)
    except ValueError:
        return False
    return newer and not on_disk and not merging and latest != tried \
        and not breaking(current, latest)


LAB_EVERY = 300  # s between B1189's looks for labs on old code
LAB_LOOKED = [0.0]
LAB_BUSY = [False]


def lab_tick() -> None:
    """B1189: every LAB_EVERY s, in a thread: restart the run page's labs and the device pages running the lab
    whose agent-lab commit (or own lab chat files) changed, so a lab updates without being opened."""
    if not AUTO_UPGRADE[0] or LAB_BUSY[0] or time.time() - LAB_LOOKED[0] < LAB_EVERY:
        return
    LAB_LOOKED[0] = time.time()
    LAB_BUSY[0] = True

    def look() -> None:
        try:
            from agent_runner import device_page, devices, web_lab
            if shutil.which('agent-lab') and web_lab.upgrade():  # B1198: even when no lab runs in this process
                log('agent-lab changed: reinstalled it from its checkout')
            n = web_lab.refresh() + device_page.restart_stale_labs(devices.state_dir() / 'pages')
            if n:
                log(f'agent-lab changed: restarted {n} lab(s) on its new code')
        except Exception as e:  # noqa: BLE001 - a lab look never stops the run
            log(f'lab look failed: {e}')
        finally:
            LAB_BUSY[0] = False
    threading.Thread(target=look, daemon=True).start()


def auto_upgrade(merging: bool) -> threading.Thread | None:
    """The run loop's tick: start `upgrade` in a thread when `auto_upgrade_due`. The loop's own
    `restart_if_upgraded` then restarts on what it installed, keeping the keys (AGENT_RUNNER_KEEP)."""
    from agent_runner import __version__
    lab_tick()
    latest = LATEST_SAID[0]
    if not AUTO_UPGRADE[0] or not auto_upgrade_due(latest, __version__, installed_version(), merging,
                                                   AUTO_TRIED[0]):
        return None
    AUTO_TRIED[0] = latest
    log(f'agent-runner {latest} is out (this run is {__version__}): upgrading by itself ([run] auto_upgrade)')
    t = threading.Thread(target=upgrade, daemon=True)
    t.start()
    return t


def latest_release(timeout: float = 3) -> str | None:
    """The version on main (LATEST), or None when it cannot tell (offline, GitHub down)."""
    import urllib.request
    try:
        return VERSION.search(urllib.request.urlopen(LATEST, timeout=timeout).read().decode())[1]
    except Exception:
        return None


def upgrade_at_start(auto: bool) -> bool:
    """F594: as the run starts, before its first tick: with [run] auto_upgrade on and a newer release due
    (`auto_upgrade_due`), upgrade and restart on it, so no task or merge starts on stale code. False (go on
    at once) when off, offline, nothing due or the upgrade failed; it returns only when no restart happened."""
    clear_old_exe()
    clear_old_tool_dir()
    if not auto:
        return False
    from agent_runner import __version__
    latest = latest_release()
    if not latest or not auto_upgrade_due(latest, __version__, installed_version(), False, AUTO_TRIED[0]):
        return False
    AUTO_TRIED[0] = latest
    LATEST_SAID[0] = latest
    log(f'agent-runner {latest} is out (this run is {__version__}): upgrading before the run starts')
    if not upgrade() or not UPGRADED[0]:
        return False
    log(f'restarting on {installed_version()} before the first task')
    restart_run()
    return True


_upgrade_seen: str | None = None
UPGRADED = [False]  # F149: this run installed the version on disk itself (`u`, auto_upgrade): it restarts on it
RESTART_NEEDED = ['']  # F149: which newer code only a person restarts the run on ('': none); the page says so
RESTART = [False]  # F97: the `restart` key was sent: the next tick with no merge going restarts the run


def restart_if_upgraded() -> None:
    """Re-exec this run on the version now installed under it (`uv tool upgrade`, a pull in a clone), so the
    loop never runs older code than the `done` and Stop hook the sessions call by path. The new process
    adopts the sessions, merges and gates like any restart. Called only with no merge thread going.

    On Windows `restart_run` hands over to a new process (F638). Not across a breaking
    version, whose CHANGELOG a human reads first. The new version must be seen on two ticks, so a restart
    never lands mid-install."""
    global _upgrade_seen
    from agent_runner import __version__
    if RESTART[0]:
        RESTART[0] = False
        log(f'restarting the run, keeping {state_line()}')
        return restart_run()
    new = installed_version()
    if not new or new == __version__:
        return
    if breaking(__version__, new):
        if _upgrade_seen != new:
            log(f'agent-runner {new} is installed (this run is {__version__}): a breaking version, so no restart '
                f'by itself; read CHANGELOG.md, then restart the run')
        _upgrade_seen = new
        return
    if not AUTO_UPGRADE[0] and not UPGRADED[0]:  # F149: nothing restarts by itself
        if _upgrade_seen != new:
            log(f'agent-runner {new} is installed (this run is {__version__}): restart the run to use it '
                f'([run] auto_upgrade is off)')
        _upgrade_seen = new
        return
    if _upgrade_seen != new:
        _upgrade_seen = new  # once more next tick, then restart
        return
    log(f'agent-runner {new} is installed (this run is {__version__}); restarting on it, keeping {state_line()}')
    restart_run()


CODE = {'on': None, 'held': False, 'person': ''}  # tree started on; a due restart a merge holds up; the tree a person restarts for


def code_tree(root: str | Path) -> str | None:
    """F149: the committed agent_runner code (its git tree) of the source checkout `root`; None when it is not one."""
    if not (Path(root) / '.git').exists():
        return None
    try:
        return gitops.git('rev-parse', '-q', '--verify', 'HEAD:agent_runner', cwd=root, timeout=20).stdout.strip() or None
    except (OSError, sp.TimeoutExpired):
        return None


def code_on_main(root: str | Path) -> bool:
    """F149: `root` is on its main branch, with no edits to agent_runner's code under way."""
    try:
        on = gitops.git('symbolic-ref', '-q', '--short', 'HEAD', cwd=root, timeout=20).stdout.strip()
        if on not in ('main', 'master'):
            return False
        st = gitops.git('--no-optional-locks', 'status', '--porcelain', '-uno', '--',
                        'agent_runner', cwd=root, timeout=20)
        return not st.returncode and not st.stdout.strip()
    except (OSError, sp.TimeoutExpired):
        return False


def code_start(auto: bool) -> None:
    """F149: as the run starts: [run] auto_upgrade, and the code it runs."""
    AUTO_UPGRADE[0] = auto
    root = Path(__file__).resolve().parents[1]
    CODE.update(on=code_tree(root), held=False, person='')
    if CODE['on']:
        try:  # B1101: so `agent-runner upgrade` in another process can tell the run is behind main
            (root / '.git' / RUN_CODE_FILE).write_text(CODE['on'] + '\n')
        except OSError:
            pass
    RESTART_NEEDED[0] = ''


def code_restart(changed: bool, auto: bool, merging: bool, current: str, installed: str | None,
                 windows: bool = False) -> str:
    """F149: what changed code on main asks for now: 'restart', 'person' (only a person restarts the run on it:
    auto_upgrade is off, a breaking version, Windows), or '' (nothing, or not yet)."""
    if not changed:
        return ''
    if not auto or windows or not installed or breaking(current, installed):
        return 'person'
    return '' if merging else 'restart'


def watch_code(merging: bool) -> None:
    """F149, B227: the run loop's tick: restart a run from a source checkout once its code changed on main, at the
    first tick with no merge under way; else note for the run page that a person must (`RESTART_NEEDED`)."""
    from agent_runner import __version__
    root, installed = Path(__file__).resolve().parents[1], installed_version()
    tree = code_tree(root) if CODE['on'] else None
    CODE['held'] = False
    if tree and code_on_main(root):  # elsewhere, or edits under way: what a person was asked still holds
        changed = tree != CODE['on']
        what = code_restart(changed, AUTO_UPGRADE[0], merging, __version__, installed)
        CODE['held'] = changed and not what
        if what == 'restart':
            log(f"agent-runner's code changed on main; restarting on it, keeping {state_line()}")
            return restart_run()
        CODE['person'] = tree if what == 'person' else ''
    newer = installed if installed and installed != __version__ and (
        breaking(__version__, installed) or not AUTO_UPGRADE[0]) else ''
    RESTART_NEEDED[0] = '' if UPGRADED[0] else '-'.join(x for x in (newer, CODE['person']) if x)


def ask_restart() -> None:
    """F97: the `restart` key: the settings that apply on the next run wait for it."""
    RESTART[0] = True
    log('restarting between merges, to take the settings that wait for it; the running tasks keep going')


def restart_run() -> None:
    """Re-exec this run as it was started; the new process reads the settings again and adopts the sessions."""
    sys.stdout.flush()
    from agent_runner.settings_live import KEPT
    from agent_runner import cap_hold
    # what the keys set lives in this process: the new one takes it over (see `kept_keys`)
    os.environ['AGENT_RUNNER_KEEP'] = json.dumps({'slots': SLOTS, 'paused': PAUSED[0], 'power': POWER,
                                                  'stop': stopping(), 'forced': FORCED[0],
                                                  'forced_since': cap_hold.FORCE_SINCE[0],  # F879
                                                  **({'kept': KEPT} if KEPT else {})})
    if plat.WINDOWS:
        return hand_over_run()
    # B1231: the page-only process serves the page (and its chats) until the new code takes it over at its start
    from agent_runner.teardown import close_page
    close_page(True)
    sys.stdout.flush()
    os.execv(sys.executable, sys.orig_argv)  # run.lock's fd closes on exec; the new process takes it again


HANDOVER_ENV = 'AGENT_RUNNER_HANDOVER'  # F638: the pid of the run handing over to this process on Windows


def handing_over() -> bool:
    """F638: this process was started by a run handing over to it (Windows), and that run is still up: wait for run.lock."""
    try:
        pid = int(os.environ.get(HANDOVER_ENV) or 0)
    except ValueError:
        return False
    return bool(pid) and plat.alive(pid)


def hand_over_run(popen=sp.Popen, leave=os._exit) -> None:
    """F638: Windows has no exec: start a new run process (same argv, the keys in AGENT_RUNNER_KEEP, the same
    console) that waits for run.lock, then end this one. The new one adopts the sessions and merges like any
    restart; the run page stays up through the page-only process meanwhile, and the helpers (the control server,
    the web terminals) end here so the new run starts them on the new code."""
    from agent_runner.control import control_server_live
    from agent_runner.teardown import close_page
    env = {**os.environ, HANDOVER_ENV: str(os.getpid())}
    try:
        popen(list(sys.orig_argv), env=env)
    except OSError as e:
        log(f'restart: could not start the new run ({e}); this one goes on')
        return
    if pid := control_server_live():
        plat.terminate(pid)
    close_page(True)  # the page-only process serves the page until the new run takes it; the web terminals close
    log('restart: handed over to the new run process')
    sys.stdout.flush()
    leave(0)  # run.lock goes with this process


