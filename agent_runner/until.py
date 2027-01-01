"""F427a: until checks, what a blocked task can wait on that this machine can read by itself, with no agent session and
no model call.

A check is one of four kinds, written `kind:value`; nothing else is taken, so never a command of its own:

    version:X.Y.Z    the agent-runner serving this run is at least that
    release:X.Y.Z    this project has released that version or a newer one: a git tag vX.Y.Z or X.Y.Z (B1273)
    login:PROVIDER   that login works, as far as this machine's files say
    tool:NAME        a shared tool or device is free
    check:NAME       [run.checks.NAME] in runner.toml: `cmd` exits 0 passed, 75 not yet, anything else cannot run
    date:YYYY-MM-DD  that day has come, on this machine's clock (F491: a task that only waits for a date)
    reply:O/R#N      someone else replied on that GitHub issue or pull request, or merged it (F597, until_reply)
    host:NAME        that machine answers ssh (F792: a sleeping laptop, an offline test bench); NAME as ~/.ssh/config knows it

`problem` says why a check is refused, `label` what the screens call it, and `run` answers it once: (PASSED, NOT_YET or
CANNOT, words).
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

from agent_runner import plan as P, plat, reaper
from agent_runner import state as S

PASSED, NOT_YET, CANNOT = 'passed', 'not yet', 'cannot run'
EXITS = {0: PASSED, 75: NOT_YET}  # sysexits' TEMPFAIL, as a shared tool's busy
KINDS = ('version', 'release', 'login', 'tool', 'check', 'date', 'reply', 'host')  # F792 host:NAME  # F597 reply:OWNER/REPO#N (until_reply)
DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


def today() -> 'datetime.date':
    """This machine's date; tests replace it."""
    import datetime
    return datetime.date.today()
CLAUDE_KEYS = ('CLAUDE_CODE_OAUTH_TOKEN', 'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN')
CHECK_TIMEOUT = 10.0  # s a named check may take, as shared_tools.CHECK_TIMEOUT
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')
HOST = re.compile(r'(?:[A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9][A-Za-z0-9_.:-]*')  # F792: [user@]host, never an option
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', '-o', 'StrictHostKeyChecking=accept-new']  # tests replace it


class Refused(ValueError):
    """A check that is not one, or names what this project does not have; its text says why."""


def checks(c=None) -> dict[str, dict]:
    """{name: {cmd, label}} of [run.checks]."""
    c = c or S.C
    return {n: {'cmd': t['cmd'], 'label': t.get('label') or n} for n, t in ((c.run.get('checks') if c else None) or {}).items()}


def read(text: str, c=None) -> tuple[str, str]:
    """(kind, value) of the check `text`; Refused when it is none, or names what is not here."""
    c = c or S.C
    text = text.strip()
    kind, sep, value = text.partition(':')
    if not sep or kind not in KINDS:
        raise Refused(f'no such check: {text!r}; use version:X.Y.Z (agent-runner), release:X.Y.Z (this project), login:PROVIDER, tool:NAME, check:NAME or '
                      'date:YYYY-MM-DD, reply:OWNER/REPO#N or host:NAME (a command goes in [run.checks.NAME] in runner.toml)')
    if kind == 'reply':
        from agent_runner.until_reply import REF
        if not REF.fullmatch(value):
            raise Refused(f'{text!r}: a reply wait names a GitHub issue or pull request, reply:owner/repo#4')
        return kind, value
    if kind == 'host':
        if not HOST.fullmatch(value):
            raise Refused(f'{text!r}: a host is a name ssh knows, host:macbook or host:me@10.0.0.5')
        return kind, value
    if kind == 'date':
        if not DATE.fullmatch(value) or not _day(value):
            raise Refused(f'{text!r}: a date is a real day written date:2026-12-03')
        return kind, value
    if kind in ('version', 'release'):
        if not VERSION.fullmatch(value):
            raise Refused(f'{text!r}: a version is three numbers, {kind}:0.66.0')
        return kind, value
    known = _known(kind, c)
    if not NAME.fullmatch(value) or value not in known:
        what = {'login': 'provider', 'tool': 'shared tool or device', 'check': 'check'}[kind]
        none = {'tool': 'this project has none ([run.tools] in runner.toml, or a device on the Tools page)',
                'check': 'this project names none ([run.checks] in runner.toml)'}.get(kind, '')
        raise Refused(f'no {what} named {value!r}; ' + (f'there is: {", ".join(known)}' if known else none))
    return kind, value


def _known(kind: str, c) -> list[str]:
    from agent_runner import shared_tools
    from agent_runner.config import CLI_PROVIDERS, PROVIDERS
    if kind == 'login':
        return list(dict.fromkeys([*PROVIDERS, *CLI_PROVIDERS, *c.providers]))  # B1354: and agy's
    return list(shared_tools.specs(c) if kind == 'tool' else checks(c))


def problem(text: str, c=None) -> str:
    """Why the check `text` is refused, or ''."""
    try:
        read(text, c)
    except Refused as e:
        return str(e)
    kind, _, value = text.strip().partition(':')
    if kind == 'version' and not _own(c or S.C):
        from agent_runner import __version__
        if VERSION.match(__version__) and _num(value) > _num(__version__):
            return (f'{text.strip()!r} waits for agent-runner {value}, above its newest ({__version__}); '
                    f'for this project\'s own release use release:{value}')
    return ''


def _num(v: str) -> tuple:
    return tuple(int(x) for x in VERSION.match(v).group().split('.'))


def _own(c) -> bool:
    """Is this project agent-runner itself."""
    root = Path(getattr(c, 'root', '') or '.')
    return (root / 'agent_runner' / 'until.py').is_file()


def _release(want: str, c) -> tuple[str, str]:
    """B1273: the newest of this project's git tags vX.Y.Z or X.Y.Z is at least `want`."""
    from agent_runner.config import main_checkout
    try:
        p = sp.run(['git', 'tag', '--list'], cwd=str(main_checkout(c.root)), capture_output=True, text=True,
                   timeout=CHECK_TIMEOUT)
    except (OSError, sp.TimeoutExpired) as e:
        return CANNOT, f'git tag does not run ({e})'[:120]
    if p.returncode:
        return CANNOT, 'git tag failed'
    tags = [t.strip().removeprefix('v') for t in p.stdout.splitlines()]
    have = max((_num(t) for t in tags if VERSION.fullmatch(t)), default=None)
    if have is None:
        return NOT_YET, 'this project has no release yet'
    words = 'the newest release is ' + '.'.join(map(str, have))
    return PASSED if have >= _num(want) else NOT_YET, words


def label(text: str, c=None) -> str:
    """What the screens call the check `text`, as in 'waits for <label>'."""
    from agent_runner import shared_tools
    c = c or S.C
    kind, _, value = text.strip().partition(':')
    if kind == 'tool':
        return shared_tools.label(value, c)
    if kind == 'check':
        return (checks(c).get(value) or {}).get('label', value)
    return {'version': f'version {value}', 'release': f'release {value}', 'login': f'{value} login', 'date': value,
            'reply': f'a reply on {value}', 'host': f'{value} to answer'}.get(kind, text)


def run(text: str, c=None) -> tuple[str, str]:
    """Run the check `text` once, now: (PASSED, NOT_YET or CANNOT, its words). Never raises for what it names being gone."""
    c = c or S.C
    try:
        kind, value = read(text, c)
    except Refused as e:
        return CANNOT, str(e)
    if kind == 'reply':
        from agent_runner import until_reply
        return until_reply.run(value, c)
    return {'version': _version, 'release': _release, 'login': _login, 'tool': _tool, 'check': _named, 'date': _date, 'host': _host}[kind](value, c)


def _host(name: str, c) -> tuple[str, str]:
    """F792: ssh NAME true, keys only; it answers (any exit but ssh's own 255) passed, no answer not yet."""
    try:
        p = sp.run([*SSH, name, 'true'], stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.PIPE,
                   timeout=CHECK_TIMEOUT + 5)
    except FileNotFoundError:
        return CANNOT, 'ssh is not on this machine'
    except OSError as e:
        return CANNOT, f'ssh does not start ({e})'[:120]
    except sp.TimeoutExpired:
        return NOT_YET, f'{name} did not answer'
    if p.returncode != 255:
        return PASSED, f'{name} answers'
    why = next((x.strip() for x in p.stderr.decode('utf-8', 'replace').splitlines() if x.strip()), '')
    return NOT_YET, (f'{name} does not answer: {why}' if why else f'{name} does not answer')[:120]


def _day(value: str):
    import datetime
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def _date(value: str, c) -> tuple[str, str]:
    now = today()
    return (PASSED if now >= _day(value) else NOT_YET), f'today is {now.isoformat()}'


def serving_version(c) -> str:
    """The version of the run that is up (its STATE); with none up this process's own. '' when it cannot be told."""
    from agent_runner import __version__
    if f := plat.lock(c.notes('run.lock')):
        f.close()
        return __version__
    try:
        return str(json.loads(c.notes('STATE').read_text(encoding='utf-8')).get('version') or '')
    except (OSError, ValueError, AttributeError):
        return ''


def _version(want: str, c) -> tuple[str, str]:
    have = serving_version(c)
    if not VERSION.match(have):
        return CANNOT, "the run's version cannot be told"

    def num(v: str) -> tuple:
        return tuple(int(x) for x in VERSION.match(v).group().split('.'))
    return PASSED if num(have) >= num(want) else NOT_YET, f'the run is on {have}'


def _login(provider: str, c) -> tuple[str, str]:
    from agent_runner import login
    if provider == 'claude':
        return _claude(c)
    if provider == 'antigravity':  # B1354: signed in is not enough while `agy usage` says a pool is used up
        from agent_runner import antigravity
        if not antigravity.logged_in():
            return NOT_YET, 'agy is not signed in'
        if got := antigravity.cap():
            return NOT_YET, got[1]
        return PASSED, 'signed in, usage left'
    creds = login.stored()
    ok, words = login.login_of(provider, c.providers, creds)
    if ok and not login.needs_none(provider, c.providers):
        cred = creds.get(provider if provider in c.providers else login.PI_IDS.get(provider, provider))
        ends = cred.get('expires') if isinstance(cred, dict) and cred.get('type') == 'oauth' else None
        # one that can be renewed is renewed by itself
        if isinstance(ends, (int, float)) and not cred.get('refresh') and ends / 1000 <= time.time():
            return NOT_YET, 'the login has expired'
    return PASSED if ok else NOT_YET, words


def _claude(c) -> tuple[str, str]:
    from agent_runner import watch
    agent = c.run['agent']
    if agent != 'claude':
        return CANNOT, f'the login of [run] agent = {agent!r} cannot be read here'
    if not watch.own_claude_login(agent):
        key = next((k for k in CLAUDE_KEYS if os.environ.get(k)), '')
        return (PASSED, f'env {key}') if key else (CANNOT, "sessions do not use Claude Code's own login, and theirs cannot be read here")
    path = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / '.credentials.json'
    said = watch.claude_login(path=path, agent=agent)
    if said and not said.startswith('Claude login expires in'):  # that one still works
        return NOT_YET, said
    try:
        there = bool(json.loads(path.read_text(encoding='utf-8'))['claudeAiOauth'].get('refreshToken'))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        there = False
    if not there:  # claude_login says nothing then on macOS, which keeps the login in the Keychain
        return CANNOT, 'the Claude login cannot be read on this machine' + (
            ' (it is in the Keychain)' if sys.platform == 'darwin' else '')
    return PASSED, said or 'logged in'


def _tool(name: str, c) -> tuple[str, str]:
    from agent_runner import shared_tools as T
    state, who = T.check(name, c)
    if state == T.FREE and (u := T.used(P.lines(c.todo), T._state()).get(name)):
        state, who = T.BUSY, u[0]  # a running task has it, whatever its check says
    if state == T.BUSY:
        return NOT_YET, f'held by {who}' if who else 'in use'
    return {T.FREE: (PASSED, 'free'), T.MISSING: (NOT_YET, who or 'not connected')}.get(state, (CANNOT, who or 'unknown'))


def _named(name: str, c) -> tuple[str, str]:
    """[run.checks.<name>]'s command, in the main checkout, as shared_tools.check runs a tool's."""
    from agent_runner.config import main_checkout
    # files, not pipes: a daemon the check leaves behind would hold a pipe open past the timeout
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            a = reaper.shell_args(checks(c)[name]['cmd'])  # B1368: what it leaves running ends with it
            p = sp.Popen(a['args'], shell=a['shell'], cwd=str(main_checkout(c.root)), stdin=sp.DEVNULL,
                         stdout=out, stderr=err, start_new_session=not plat.WINDOWS,
                         env={k: v for k, v in os.environ.items()
                              if k not in ('AGENT_RUNNER_SLOT', 'AGENT_RUNNER_WORKTREE')})
        except OSError as e:
            return CANNOT, f'its command does not start ({e})'[:120]
        try:
            rc = p.wait(timeout=CHECK_TIMEOUT)
        except sp.TimeoutExpired:
            if plat.WINDOWS:
                plat.terminate(p.pid)
            else:
                reaper.end_group(p, 5)  # B1368: the reaper ends what it started first
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except OSError:
                    pass
            try:
                p.wait(timeout=5)
            except sp.TimeoutExpired:
                pass
            return CANNOT, f'its command ran past {CHECK_TIMEOUT:g} s'

        def first(f) -> str:
            f.seek(0)
            return next((x.strip()[:80] for x in f.read(4000).decode('utf-8', 'replace').splitlines() if x.strip()), '')
        state, said = EXITS.get(rc, CANNOT), first(out)
        if state == CANNOT:
            why = first(err) or said
            return CANNOT, f'its command failed (exit {rc}{": " + why if why else ""})'
        return state, said or state
