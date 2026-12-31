"""The one entry point: `./run <command>` (or `agent-runner <command>`)."""
from __future__ import annotations

import os
import sys

USAGE = """agent-runner: AI agents work through plan/TODO.md, one task each, in parallel.

What you type
    agent-runner setup                make this repo ready: back up uncommitted work, runner.toml, a first plan
    agent-runner demo [DIR]           make the example project to try it on; starts no agent (--remove: take it away)
    agent-runner                      pick a run on this device, then open its run page, copy the link, or s:
                                      start it in the background (no terminal: starts this repo's at once)
    agent-runner --attach             start the run in the background, then the run view here (Ctrl-C leaves it; the run keeps going)
    agent-runner attach [s2]          the run view (its log, live, and its keys), or slot 2's terminal (c3:
                                      control session 3; Ctrl-b d leaves it)
    agent-runner list                 every run and session on this device, numbered, from any folder
    agent-runner attach 3             see number 3 of that list (attach <project> s2: from any folder)
    agent-runner control              a control session here: ask it "status?", to pause, add slots, file a task
    agent-runner control --new        another one beside the run; prints its claude.ai/code link
    agent-runner status               is a run up, each slot's task, merges lately, usage (-n 20: log too)
    agent-runner since [2h|yesterday] what landed, started or got stuck since you last looked (--follow: live)
    agent-runner needs                only what waits on you, one 'ID - what to do' line each
    agent-runner notify "<line>"      push one line to your home screen app
    agent-runner pause                start no new tasks and freeze running agents where they are
                                      (on Windows only the run's steps hold), stay up
    agent-runner unpause              the run goes on (the same as pause --off)
    agent-runner pause --all          every run on this device (unpause --all: each paused one goes on)
    agent-runner pause --all          every run on this device (unpause --all: every paused one goes on)
    agent-runner stop                 let running tasks finish, start no new ones (--force: now)
    agent-runner slots +1             one slot more (-1 fewer, 4: exactly four)
    agent-runner guide                how an agent you start in this repo should work with the runner (take|concepts|needs: one case)
    agent-runner login [copilot]      each provider [models] names and its login; with one: add its login
    agent-runner settings             every runner.toml key, its default and what it does; how to change one
    agent-runner spare now|on|off     use spare Claude usage: now (whenever idle), on (near the weekly reset), off
    agent-runner settings --device    this device's settings file (every project); `--device set run.home <path>` writes one
    agent-runner sheet ID --go        answer a pick sheet with its recommended picks (--picks "<Send's line>")
    agent-runner plan                 every task id, one line each
    agent-runner plan add B "Fix the menu flicker"
                                      new task B647 (B: the kind of work, see `plan kinds`)
    agent-runner plan B646            one task's full text
    agent-runner glossary [TERM]      the project's words: person, screen, code (add|forget|seed|scan)
    agent-runner pitch                landed work that waits for your yes to be pushed (approve|no PITCH)
    agent-runner wip                  your main-checkout edits a merge moved aside (show|restore|drop NAME)
    agent-runner upgrade              update agent-runner; a run that is up restarts on it

Mostly for agents (you can run these too)
    agent-runner take B646            do B646 in your own session beside a run: prints its worktree and prompt
    agent-runner take B646 --merge    after `done` there: the runner tests and merges it (--drop: give it back)
    agent-runner resume B646          continue B646's last session, cut off by a dropped network or a reboot
    agent-runner done B646 "Halve the sheet's memory" [--blocked "why"] [--changelog "Fixed: ..."]
    agent-runner finish "summary"     in a slot, after done: end the session now
    agent-runner ask "question"       in a slot: park the task under Needs you; the answer resumes the session
    agent-runner review B646          in a slot: a fresh one-shot's spec review of its diff against its brief
    agent-runner shot PAGE --width 390 [--dark]   a headless screenshot of a page and its sideways overflow
    agent-runner publish-page p.html  in a slot: the run page shows it at /concept/<ID>, claude.ai gets a copy
    agent-runner pick-links K7 A,B,C  a concept page's option links: a tap approves that option, no AI session
    agent-runner plan block B12 --after B646 "why"
    agent-runner plan move B12 top    B12 to the top: the next free agent takes it
    agent-runner plan next            the task that starts next
    agent-runner plan help            every plan command
    agent-runner key z                any key the run view takes (? lists them)
    agent-runner home [slots|plan]    where this project's runner files are: for scripts
    agent-runner home install         Runner Home: one always-on page for every project's run, from your phone
                                      (uninstall|status|list; add|remove PATH: list a project by hand)
    agent-runner context              what every session loads (rules, CLAUDE.md, AGENTS.md) and what to move out
    agent-runner cost                 where the workers' tokens go, by kind of tool call (last 7 days)
    agent-runner run once             one task in this terminal, then stop (run 3: three agents)
    agent-runner run --dry-run 3      what 3 agents would start now; starts nothing
    agent-runner force                start tasks past the usage caps (--off: caps hold; force ID: just that task)
    agent-runner help order           what runs when, and how to make one task wait for another
    agent-runner run --help           every runner option
    agent-runner --version

Run it anywhere inside the repo. Settings: runner.toml in the repo root (or AGENT_RUNNER_CONFIG).
"""

ORDER = """What runs when

Each free agent takes the first task from the top of plan/TODO.md that it's allowed to start.
Several agents run at once, so a new task starts as soon as an agent is free, unless it is told to wait.

Make a task wait for another (writing "after B646" in its text is not enough):

    agent-runner plan add B646 "Bake the letter sheet"
        -> B646a. B646, B646a, B646b never run at the same time, so they go one by one, top to bottom.

    agent-runner plan add B "Use the sheet" --after B646 --files src/menu.rs
        -> a fresh task with `| after: B646 | files: src/menu.rs`: it waits for B646, and stays off
           the files a running or finished-unmerged task touches.

    agent-runner plan block B12 --after B646 "needs the new sheet"
        -> B12 is blocked until B646 is done, then reopens by itself.

    A heading saying "in this order" or "one at a time"
        -> one task from that section at a time.

Choose what goes first:

    agent-runner plan move B12 top            first in line
    agent-runner plan move B12 after B646     right behind B646
    agent-runner plan add B "Fix it" @ after B646
    agent-runner plan add B "Fix it" @ bottom    last in the leading section
    agent-runner plan add B "Check it" --pri low
        -> a follow-up: critical (top: it breaks or blocks work), then high (behind critical,
           ahead of the rest); normal (an agent's default) and low go
           after the queued sections, in ### Follow-ups; later is parked in ### Parked.
    agent-runner plan kinds                   what each id letter means ([plan] kinds)

Never started: blocked [~] tasks, ### Stretch and ### Parked, a task with open subtasks (one that
filed them and was parked as wip/<ID> goes before them instead), a task that already failed this run,
and a finished task waiting to merge. Nor a task that names a file a running task names.

    agent-runner run --dry-run 3      what 3 free agents would start now, and why the rest wait
"""


def skill() -> None:
    """Keep the guide installed as a Claude Code skill from every command a person runs, not only `run`: anyone
    who has typed agent-runner on this machine has it. Off with `[run] install_skill = false`."""
    try:
        from agent_runner.config import cfg
        if not cfg().run['install_skill']:
            return
    except (Exception, SystemExit):  # outside a repo, or a config the command itself will complain about
        pass
    from agent_runner.guide import install
    if said := install():
        print(said, file=sys.stderr)


def user_hook() -> None:
    """B79: keep the user-level SessionStart hook (the control brief in a runner repo's main checkout) in
    Claude Code's user settings, from every command a person runs, as the skill. Off with
    `[run] install_skill = false` too."""
    try:
        from agent_runner.config import cfg, install_user_hook
        try:
            if not cfg().run['install_skill']:
                return
        except (Exception, SystemExit):
            pass
        if said := install_user_hook():
            print(said, file=sys.stderr)
    except Exception:
        pass


def ps_launcher() -> None:
    """F619: on Windows, keep `agent-runner.ps1` beside the installed exe, so PowerShell starts it quickly."""
    try:
        from agent_runner.ps_launcher import keep
        if (f := keep()) is not None:
            print(f'agent-runner: wrote {f}: PowerShell now starts agent-runner through its python.exe, '
                  f'which is quicker than agent-runner.exe', file=sys.stderr)
    except Exception:
        pass


def user_brief() -> int:
    """B79: the user-level hook's command. The control brief when the session's directory is a runner repo's
    main checkout, else nothing; never an error (it runs in every session on the machine)."""
    try:
        from agent_runner.config import user_hook_root
        if (root := user_hook_root()) is None:
            return 0
        from agent_runner import control
        text = control.user_brief(root)
        if text:
            sys.stdout.write(text)
            sys.stdout.flush()
    except BaseException:  # noqa: B036 (SystemExit from git or a bad runner.toml too): the session starts plain
        pass
    return 0


def cmd_unpause(argv: list[str]) -> int:
    """F858a: `unpause`, the same as `pause --off`: this repo's run goes on."""
    from agent_runner import cmds
    if any(x in ('-h', '--help') for x in argv):
        print('usage: agent-runner unpause\n\nThe paused run goes on: it starts tasks again and its frozen agents '
              'resume (the same as `pause --off`).')
        return 0
    return cmds.cmd_key(['--off'], f'{cmds.RUNNER} pause')


def cmd_spare(rest: list[str]) -> int:
    """F829a: `spare now` (queue (spare) tasks whenever idle, no 24 h window), `spare on` (near the weekly reset),
    `spare off`: saved for this machine in runner.local.toml, which the run that is up reads live."""
    val = {'now': 'now', 'on': True, 'off': False}.get(rest[0] if len(rest) == 1 else '')
    if val is None:
        print('usage: agent-runner spare now|on|off', file=sys.stderr)
        return 2
    from agent_runner.config import toplevel
    from agent_runner.config_settings import save_local_setting
    try:
        f = save_local_setting(toplevel(), 'run', 'spare_limit', val)
    except ValueError as e:
        print(f'agent-runner: {e}', file=sys.stderr)
        return 1
    shown = '"now"' if val == 'now' else str(val).lower()
    print(f'spare_limit = {shown} in {f}')
    return 0


def adopt_folder() -> bool:
    """A runner project with no git yet (a downloaded copy of examples/hello): make it a repo with one commit,
    so the bare command can start the run. Only a folder that holds runner.toml or plan/TODO.md."""
    import subprocess
    from pathlib import Path
    if Path('.git').exists() or not (Path('runner.toml').is_file() or Path('plan/TODO.md').is_file()):
        return False
    print('agent-runner: no git repository here: making this folder one, with its files as the first commit',
          file=sys.stderr)
    for cmd in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-qm', 'Start: the files as they came']):
        r = subprocess.run(['git', *cmd], capture_output=True, text=True)
        if r.returncode:
            print(f'agent-runner: git {cmd[0]} failed: {(r.stderr or r.stdout).strip()}', file=sys.stderr)
            return False
    return True


def utf8_streams() -> None:
    """B67: on Windows, write UTF-8 to stdout and stderr, not the console code page (cp1252): a pipe's reader
    (ssh, a control session's Bash tool) expects UTF-8 and shows '·' as '�' otherwise."""
    from agent_runner import plat
    if not plat.WINDOWS:
        return
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, 'reconfigure', None)  # a StringIO in place of the stream has none
        if reconfigure:
            try:
                reconfigure(encoding='utf-8', errors='replace')
            except (ValueError, OSError):  # a stream already written in a way it cannot change: leave it
                pass


# The commands that hand their words straight on: name: (module in agent_runner, function taking the words).
COMMANDS = {
    'done': ('done', 'main'),
    'setup': ('setup', 'main'),  # F49
    'demo': ('demo', 'main'),  # F194a: the example project
    'run': ('runner', 'cmd_run'),
    '--attach': ('cmds', 'cmd_background_attach'),  # bare, then attach: the run view in this terminal
    'attach': ('cmds', 'cmd_attach'),
    'list': ('cmds', 'cmd_list'),  # F80: every session on this device
    'control': ('cmds', 'cmd_control'),
    'context': ('context', 'main'),
    'cost': ('cost', 'main'),
    'branches': ('branches', 'main'),  # F731a: in-progress branches and their owners
    'resume': ('runner', 'cmd_resume'),
    'sheet': ('cmds', 'cmd_sheet'),  # F18
    'pick-links': ('pick_links', 'cmd_pick_links'),  # F614
    'pitch': ('pitch', 'cmd_pitch'),  # F98
    'take': ('cmds', 'cmd_take'),
    'wip': ('land', 'cmd_wip'),  # F23
    'stop': ('runner', 'cmd_stop'),
    'status': ('cmds', 'cmd_status'),
    'since': ('cmds', 'cmd_since'),
    'needs': ('cmds', 'cmd_needs'),  # F44
    'notify': ('web_push', 'cmd_notify'),  # F540
    'upgrade': ('cmds', 'cmd_upgrade'),  # B49
    'glossary': ('glossary', 'main'),  # F22
    'voice': ('voice', 'main'),  # F21
    'speech': ('speech', 'main'),  # F158: the voices Talk reads with
    'finish': ('tools', 'cmd_finish'),  # F102: a slot's agent ends its session now
    'ask': ('tools', 'cmd_ask'),  # F102: a slot's agent asks the person; the answer resumes it
    'wait-for': ('shared_tools', 'cmd_wait_for'),  # F168: a slot's agent gives up its slot for a shared tool
    'hosts': ('project_hosts', 'main'),  # F726: projects on other machines and the ssh host that reaches each
    'device': ('devices', 'cmd_device'),  # F169: the devices this project uses
    'publish-page': ('page_copy', 'cmd_publish_page'),  # F106f: a page for the person, on any engine
    'page-only': ('page_only', 'main'),  # F402b1: the run page while no run is up; the launcher's w starts it
    'retry': ('retry_tried', 'cmd_retry'),  # B1136: the run starts its tried tasks again
    'review': ('review', 'cmd_review'),  # F406e: the spec review as a one-shot, on any provider
    'login': ('login', 'main'),  # F106e: the provider logins the harness loop runs on
    'shot': ('shot', 'cmd_shot'),  # F643: a headless screenshot at a width, and its sideways overflow
    'watch': ('watcher', 'main'),  # F640: watchers, what a chat files for "wait for X and do Y"
    'new-project': ('new_project', 'main'),  # F844: a new project from a New project chat's plan
    'waste': ('waste', 'main'),  # F908: what no run or session needs any more; Home ends it
    'tray': ('tray', 'main'),  # F821: the tray icon, its mini run page popup, Waybar's module
}


def main(argv: list[str] | None = None) -> int:
    utf8_streams()
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd, rest = (argv[0], argv[1:]) if argv else ('', [])
    if argv == ['control', '--brief', '--user']:  # B79: the user-level hook, in every session on the machine
        return user_brief()
    if cmd == 'fence':  # F102: the git fence, a PreToolUse hook on every tool call of a slot: nothing else first
        from agent_runner.tools import fence_hook
        return fence_hook(rest)
    if cmd == 'fence-devices':  # F854: control sessions' hook: no ssh to an off-limits device
        from agent_runner.off_limits import hook_main
        return hook_main(rest)
    if cmd != 'merge-plan' and not os.environ.get('AGENT_RUNNER_SLOT'):  # not git's driver, not a slot's agent
        skill()
        user_hook()
        ps_launcher()
    if cmd in ('--version', '-V', 'version'):
        from agent_runner import __version__
        print(f'agent-runner {__version__}')
        return 0
    if cmd == 'plan':
        from agent_runner import plan, git_memo
        if os.path.basename(sys.argv[0]) == 'agent-runner':  # installed: name it as the user types it
            plan.PROG = 'agent-runner plan'
        if not rest:  # F620: the list only reads
            with git_memo.reads():
                return plan.main(rest)
        return plan.main(rest)
    if cmd == 'merge-plan' and len(rest) == 3:  # git's merge driver for the task list (plan_merge.install_driver)
        from agent_runner import plan_merge
        return plan_merge.merge_file(*rest)
    if cmd == 'done' and os.environ.get('AGENT_RUNNER_WORKTREE'):  # B103: a slot ticks only its own project's plan
        from agent_runner import plan
        from agent_runner.config import cfg
        if why := plan.other_project(cfg(), 'agent-runner done'):
            print(why, file=sys.stderr)
            return 3
    if cmd in COMMANDS:
        import importlib
        module, func = COMMANDS[cmd]
        if cmd == 'status':  # F620: status only reads; on Windows its repeated git reads took seconds
            from agent_runner import git_memo
            with git_memo.reads():
                return getattr(importlib.import_module(f'agent_runner.{module}'), func)(rest)
        return getattr(importlib.import_module(f'agent_runner.{module}'), func)(rest)
    if not argv:  # bare: the run in the background (outside a repository: the usage, as before)
        from agent_runner.config import toplevel
        from agent_runner import cmds
        from agent_runner.demo import hint  # F194c
        picker = cmds.picker_wanted()  # F91: at a terminal, the run picker, then the launcher
        try:
            said = hint(toplevel())
        except SystemExit as e:
            if not adopt_folder():
                if picker:
                    return cmds.cmd_pick(None, hint=hint(None))
                print(f'{e}\n{hint(None)}\nagent-runner --help: every command', file=sys.stderr)
                return 2
            said = ''
        if picker:
            from agent_runner.config import main_checkout
            return cmds.cmd_pick(main_checkout(), hint=said)
        if said:
            print(f'agent-runner: {said}', file=sys.stderr)
        from agent_runner import cmds
        return cmds.cmd_background(rest)
    if cmd == 'home' and rest[:1] and rest[0] in ('install', 'uninstall', 'status', 'list', 'serve', 'add',
                                                  'remove', 'peer', 'peers', 'trust'):  # F94: Runner Home, every project on one page
        from agent_runner import home
        return home.main(rest)
    if cmd == 'home':  # one answer for every script: never rebuild these paths by hand
        from agent_runner.config import cfg
        c = cfg()
        what = {'': c.home, 'slots': c.slots_dir, 'plan': c.plan_dir}.get(rest[0] if rest else '')
        if what is None or len(rest) > 1:
            print('agent-runner home [slots|plan]', file=sys.stderr)
            return 2
        print(what)
        return 0
    if cmd == 'force' and rest and not rest[0].startswith('-'):  # F468: `force ID`, just that task
        from agent_runner import cap_hold
        return cap_hold.cmd_force_id(rest[0])
    if cmd in ('pause', 'unpause') and rest == ['--all']:  # F858b: every run on this device, any folder
        from agent_runner.pause_all import pause_all
        return pause_all(cmd == 'pause')
    if cmd == 'stop' and '--all' in rest:  # F862: every run up on this device
        from agent_runner.stop_where import stop_all
        return stop_all([x for x in rest if x != '--all'])
    if cmd == 'unpause':  # F858a
        return cmd_unpause(rest)
    if cmd in ('pause', 'force', 'slots', 'key'):
        from agent_runner import cmds
        return cmds.cmd_key(rest, f'{cmds.RUNNER} {cmd}')
    if cmd == 'guide':
        from agent_runner.guide import cmd_guide  # C2: `guide <topic>` prints one branch's page
        return cmd_guide(rest)
    if cmd == 'spare':  # F829a: `spare now|on|off` sets [run] spare_limit for this machine; the run reads it live
        return cmd_spare(rest)
    if cmd == 'settings' and rest[:1] == ['--device']:  # F575: this device's settings file
        from agent_runner.device_settings import cmd_device
        try:
            from agent_runner.config import toplevel
            here = toplevel()
        except (SystemExit, Exception):  # noqa: BLE001 - outside a repo: no source to compare
            here = None
        return cmd_device(rest[1:], here)
    if cmd == 'settings':  # B28
        from agent_runner.config import settings_reference, settings_in_force, toplevel
        print(settings_reference(), end='')
        try:
            print(settings_in_force(toplevel()), end='')  # F574: each set value and its source
        except SystemExit as e:  # a settings file that does not read: say so
            print(f'# Set here: unreadable: {e}')
        except Exception:  # noqa: BLE001 - outside a repo the reference is all
            pass
        return 0
    if cmd == 'help' and rest[:1] == ['order']:
        print(ORDER)
        return 0
    print(USAGE, file=sys.stderr if cmd not in ('-h', '--help', 'help') else sys.stdout)
    return 0 if cmd in ('-h', '--help', 'help') else 2
