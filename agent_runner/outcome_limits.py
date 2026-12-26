"""Limits on where a skipped check goes (the by-hand list, a follow-up task):

- F798: 3 or more by-hand checks waiting on one missing machine (a test host, a VM) file one task to set that
  machine up, instead of listing each check.
"""
from __future__ import annotations

import re
import time

ROLLUP_MIN = 3
HOSTS = re.compile(r'\b([\w-]*-vm|vm|test host|[\w-]+ host)\b', re.I)


def resource_of(check: str, tools: dict | None = None) -> str:
    """F798: the missing machine a by-hand check waits on (a VM, a test host); '' when none. A device in a person's
    hand (a phone, a watch) is not one: its checks already show as one group under that device's heading."""
    from agent_runner.outcome import tool_for
    if tool_for(check, tools):
        return ''  # a configured tool is not missing
    m = HOSTS.search(check or '')
    return m.group(1).lower() if m else ''


def setup_argv(res: str, checks: list[tuple[str, str]]) -> list[str]:
    """F798: `plan add` arguments of the one task that sets `res` up for the checks waiting on it."""
    listed = '; '.join(f'{t}: {ch}' for t, ch in checks[:8]) + ('; …' if len(checks) > 8 else '')
    return ['T', f'Set up {res} so agents can run checks on it: {len(checks)} by-hand checks wait on it ({listed}). '
                 f'Register it under [run.tools] (or build a test host on a spare machine); if only a person can '
                 f'(plug in a device), block asking for that one step. Then run the checks. '
                 f'Check: `agent-runner hosts` or [run.tools] lists {res}', '--pri', 'low']


def rollup(c, r: dict, tools: dict | None, add, skip=lambda ch: False) -> dict:
    """F798: `r` (the by-hand list) with the checks of any missing thing named by ROLLUP_MIN or more checks moved
    into one setup task (`add(argv)` -> its id; when it files nothing the checks stay listed). `skip(check)`: a
    check never rolled up (a resource the project forbids, B1143)."""
    groups: dict[str, list[tuple[str, str]]] = {}
    for tid, v in (r.get('items') or {}).items():
        for ch in v.get('checks') or []:
            if not skip(ch) and (res := resource_of(ch, tools)):
                groups.setdefault(res, []).append((tid, ch))
    rolled = r.setdefault('rolled', {})
    for res, chs in groups.items():
        if len(chs) < ROLLUP_MIN and res not in rolled:
            continue
        got = (rolled.get(res) or {}).get('task') or add(setup_argv(res, chs))
        if not got:
            continue
        gone = {(t, ch) for t, ch in chs}
        rolled[res] = {'task': got, 'checks': [*((rolled.get(res) or {}).get('checks') or []), *[ch for _t, ch in chs]],
                       'at': time.time()}
        for tid, v in list(r['items'].items()):
            v['checks'] = [ch for ch in v.get('checks') or [] if (tid, ch) not in gone]
            if not v['checks']:
                del r['items'][tid]
    return r


# --- B1143: a check that needs a resource the project's rules forbid goes straight to the by-hand list ---
FORBID = re.compile(r'\b(?:never|do not|don\'t)\s+(?:start|run|boot|use|launch|touch|spin up|open)\s+(?:up\s+)?'
                    r'(?:the\s+|a\s+|an\s+)?`?([A-Za-z][\w.-]*)`?', re.I)
NOT_NAMES = {'it', 'them', 'this', 'that', 'any', 'anything', 'more', 'another', 'tests', 'the', 'one', 'two',
             'all', 'out', 'and', 'your', 'its', 'other', 'test', 'command', 'commands', 'script', 'scripts'}


def forbidden(c) -> list[str]:
    """B1143: the resources the project's rules file says never to start or use ('never start windows-vm')."""
    try:
        from agent_runner.guide import rules_file
        f = rules_file(c)
    except (AttributeError, KeyError, TypeError, OSError):
        root = getattr(c, 'root', None)
        f = next((root / n for n in ('AGENTS.md', 'CLAUDE.md') if root and (root / n).is_file()), None)
    try:
        text = f.read_text(encoding='utf-8') if f else ''
    except OSError:
        text = ''
    return list(dict.fromkeys(n.rstrip('.').lower() for n in FORBID.findall(text)
                              if len(n.rstrip('.')) >= 3 and n.rstrip('.').lower() not in NOT_NAMES))


def names_forbidden(check: str, names) -> str:
    """B1143: the forbidden resource `check` names; '' when none."""
    low = (check or '').lower()
    return next((n for n in names if re.search(rf'(?<![\w-]){re.escape(n)}(?![\w-])', low)), '')


# --- B1142: a skipped check gets one follow-up at most ---
FOLLOW_UP = re.compile(r'^\s*(?:Next try at\s+)*Run the checks?\b', re.I)


def is_check_follow_up(title: str) -> bool:
    """B1142: the task is itself a follow-up that runs a check another task skipped ('Run the check F23 …')."""
    return bool(FOLLOW_UP.match(title or ''))


def checks_by_hand(o: dict) -> dict:
    """B1142: `o` with a check follow-up's skipped checks on the by-hand list, so no further task is filed."""
    if not o.get('checks'):
        return o
    o = {**o, 'by_hand': list(dict.fromkeys([*(o.get('by_hand') or []), *o['checks']])), 'checks': []}
    if o.get('result') == 'check skipped':
        o['result'] = 'fixed'
    return o


# --- B1230: the runner's own state (upgrade, restart, version, run-log evidence) is never a person's item ---
RUNNER = re.compile(r'agent[- ]runner|\bthe runner\b|\brun log\b|runner\.log', re.I)
SELF_ACT = re.compile(r'\bupgrade|\bupdate|\brestart|\bversion\b|\binstall|\brun log\b|runner\.log|\brepair(?:ed)?\b'
                      r'|\blands?\b|\blanded\b|\bmerge', re.I)
MERGE_LOG = re.compile(r'failing merge.*repair|repair session', re.I)
VERSION = re.compile(r'\b(\d+\.\d+\.\d+)\b')


def runner_self(text: str) -> bool:
    """B1230: an item about agent-runner's own upgrade, restart, version or run-log evidence: the runner does it
    (auto_upgrade, ssh to its hosts) or reads it from its log, so no person is asked."""
    t = text or ''
    return bool((RUNNER.search(t) and SELF_ACT.search(t)) or MERGE_LOG.search(t))


def version_of(text: str) -> str:
    m = VERSION.search(text or '')
    return m[1] if m else ''


def version_passed(text: str, installed: str | None) -> bool:
    """B1230: the item names a version the installed one has reached or passed."""
    want = version_of(text)
    if not want or not installed:
        return False
    try:
        return tuple(int(x) for x in installed.split('.')[:3]) >= tuple(int(x) for x in want.split('.'))
    except ValueError:
        return False


# --- T211: a version item checks every known host's installed version over ssh, not just this machine's ---

HOST_VERSION_SH = 'agent-runner --version 2>/dev/null || ~/.local/bin/agent-runner --version 2>/dev/null'


def host_versions(hosts, run=None) -> dict:
    """T211: {host: installed version or None (unreachable, not installed)}, read over ssh on each host."""
    if run is None:
        from agent_runner.hosts import ssh_run as run
    out = {}
    for h in hosts:
        try:
            m = re.search(r'(\d+\.\d+(?:\.\d+)?)', run(h, HOST_VERSION_SH) or '')
            out[h] = m[1] if m else None
        except Exception:  # noqa: BLE001 - an unreachable host is reported, never raised
            out[h] = None
    return out


def hosts_behind(text: str, versions: dict) -> list[str]:
    """T211: the hosts whose version did not reach the item's version (or could not be read)."""
    return sorted(h for h, v in versions.items() if not version_passed(text, v))
