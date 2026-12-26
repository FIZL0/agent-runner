"""F854: off-limits devices, machines a person marks so no session reaches them (their people are using them).

`[devices] off_limits` (runner.toml, this device's settings file or runner.local.toml; Runner Home's Devices tab
toggles it in the device file of every machine it reaches) lists them by name. Every task brief and control brief
says so (`brief_line`), and the PreToolUse hook (`guard`, through `tools.fence_hook` and `fence-devices`) refuses a
Bash call that runs ssh, scp, rsync, sftp, mosh or `device ssh|copy` toward one of them, by its name, its ssh
aliases and HostName (~/.ssh/config), or its Tailscale names and IPs. `run device ssh|copy` refuses one too."""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess as sp
import tomllib
from pathlib import Path

REMOTE = {'ssh', 'scp', 'rsync', 'sftp', 'mosh', 'sshpass', 'autossh', 'sshfs'}


def _clean(names) -> list[str]:
    return [str(n).strip() for n in (names or []) if str(n).strip()] if isinstance(names, list) else []


def device_names() -> list[str]:
    """The list in this device's settings file (what Runner Home writes)."""
    from agent_runner.device_settings import device_path
    try:
        data = tomllib.loads(device_path().read_text(encoding='utf-8'))
    except (OSError, tomllib.TOMLDecodeError):
        return []
    return _clean((data.get('devices') or {}).get('off_limits'))


def names(root: str | Path | None = None) -> list[str]:
    """Every off-limits device in force here: the project's settings and this device's, in order, once each."""
    out = []
    try:
        from agent_runner.config import cfg, main_checkout
        out = _clean(cfg(Path(root) if root else main_checkout()).raw.get('devices', {}).get('off_limits'))
    except (Exception, SystemExit):  # noqa: BLE001 - outside a repo: the device file alone
        pass
    return list(dict.fromkeys([*out, *device_names()]))


def set_device(name: str, on: bool) -> list[str]:
    """Mark `name` off limits (or not) in this device's settings file; the new list."""
    from agent_runner.device_settings import set_device as write
    name = name.strip()
    if not name or not re.fullmatch(r'[\w.:@-]+', name):
        raise ValueError(f'not a device name: {name!r}')
    now = [n for n in device_names() if n.lower() != name.lower()] + ([name] if on else [])
    write('devices.off_limits', json.dumps(now))
    return now


def _ssh_config() -> list[tuple[list[str], str]]:
    """(Host patterns, HostName) of each Host block in ~/.ssh/config and its Include files."""
    out: list = []
    seen: set = set()

    def read(f: Path) -> None:
        if f in seen or not f.is_file():
            return
        seen.add(f)
        try:
            lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
        except OSError:
            return
        for ln in lines:
            w = ln.strip().replace('=', ' ', 1).split()
            if not w or w[0].startswith('#'):
                continue
            k = w[0].lower()
            if k == 'host':
                out.append([w[1:], ''])
            elif k == 'hostname' and out and len(w) > 1:
                out[-1][1] = w[1]
            elif k == 'include':
                for pat in w[1:]:
                    p = Path(os.path.expanduser(pat))
                    p = p if p.is_absolute() else Path.home() / '.ssh' / p
                    for g in sorted(p.parent.glob(p.name)):
                        read(g)
    read(Path.home() / '.ssh' / 'config')
    return [(h, n) for h, n in out]


_TAIL: list = [0.0, []]


def _tailscale() -> list[set[str]]:
    """Each Tailscale peer's names and IPs (lowercase), or none when tailscale is not here; kept a minute."""
    import time
    if time.monotonic() - _TAIL[0] < 60:
        return _TAIL[1]
    _TAIL[:] = [time.monotonic(), _tailscale_now()]
    return _TAIL[1]


def _tailscale_now() -> list[set[str]]:
    try:
        r = sp.run(['tailscale', 'status', '--json'], capture_output=True, text=True, timeout=5)
        data = json.loads(r.stdout or '{}')
    except (OSError, sp.SubprocessError, ValueError):
        return []
    out = []
    for p in [data.get('Self') or {}, *(data.get('Peer') or {}).values()]:
        dns = str(p.get('DNSName') or '').rstrip('.').lower()
        out.append({x for x in (str(p.get('HostName') or '').lower(), dns, dns.split('.')[0],
                                *(str(i).lower() for i in p.get('TailscaleIPs') or [])) if x})
    return out


def aliases(off: list[str], ssh_conf=None, tail=None) -> set[str]:
    """Every name and address that reaches a device in `off` (lowercase): itself, ssh aliases sharing its name or
    HostName, their HostNames, the runner's devices of that name (their host), Tailscale names and IPs."""
    want = {n.lower() for n in off}
    if not want:
        return set()
    ssh_conf = _ssh_config() if ssh_conf is None else ssh_conf
    for _ in range(2):  # an alias's HostName can lead to another alias
        for hosts, hn in ssh_conf:
            hs = {h.lower() for h in hosts if not any(c in h for c in '*?!')}
            if hs & want or (hn and hn.lower() in want) or (hn and hn.lower().split('.')[0] in want):
                want |= hs | ({hn.lower()} if hn else set())
    try:
        from agent_runner.devices import load
        for n, d in load()['devices'].items():
            if n.lower() in want or str(d.get('host') or '').lower() in want or str(d.get('alias') or '').lower() in want:
                want |= {x.lower() for x in (n, d.get('host'), d.get('alias')) if x}
    except Exception:  # noqa: BLE001 - no device store: names alone
        pass
    for peer in (_tailscale() if tail is None else tail):
        if peer & want or {p.split('.')[0] for p in peer} & want:
            want |= peer
    return want


def _host(word: str) -> str:
    """The host a word names: `user@host:path`, `ssh://user@host:22/x`, `host` -> host (lowercase)."""
    w = re.sub(r'^[a-z+]+://', '', word.strip().lower())
    w = w.rsplit('@', 1)[-1]
    if w.startswith('['):
        return w[1:].split(']')[0]
    return w.split(':')[0].split('/')[0] if w.count(':') <= 1 else w


def refuse(command: str, reach: set[str]) -> str | None:
    """Why a shell command may not run: it reaches an off-limits device; None when it is fine."""
    if not reach or not command:
        return None
    try:
        words = shlex.split(command, comments=True)
    except ValueError:
        words = command.split()
    parts, cur = [], []
    for w in words:  # split at ; && || | (shlex keeps them glued as words)
        bits = re.split(r'(;|&&|\|\||\|)', w)
        for b in bits:
            if b in (';', '&&', '||', '|'):
                parts.append(cur)
                cur = []
            elif b:
                cur.append(b)
    parts.append(cur)
    for part in parts:
        base = [os.path.basename(w) for w in part]
        remote = any(b in REMOTE for b in base) or ('device' in base and any(b in ('ssh', 'copy') for b in base)) \
            or ('tailscale' in base and any(b in ('ssh', 'file') for b in base))
        if not remote:
            continue
        for w in part:
            words2 = [w, *(re.findall(r'[\w.@:\[\]-]+', w) if ' ' in w else [])]
            for x in words2:
                h = _host(x)
                if h in reach or ('.' in h and not h.replace('.', '').isdigit() and h.split('.')[0] in reach):
                    return (f'off-limits device: {h} is marked off limits ([devices] off_limits): a person is using '
                            'it. Never ssh to, copy to, launch on or screenshot it; leave a check only it can do in '
                            'Needs you for the person.')
    # a host kept in a variable (`h=mba; ssh $h`): a remote tool anywhere with an off-limits name anywhere
    toks = re.findall(r'[\w.@:\[\]/-]+', command.lower())
    if any(os.path.basename(t) in REMOTE for t in toks):
        for t in toks:
            h = _host(t.split('=', 1)[-1])
            if h in reach:
                return (f'off-limits device: {h} is marked off limits ([devices] off_limits): a person is using '
                        'it. Never ssh to, copy to, launch on or screenshot it.')
    return None


def guard(tool: str, inp: dict, root: str | None = None) -> str | None:
    """The hook's question: may this tool call run? Only Bash calls are looked at."""
    if tool != 'Bash':
        return None
    cmd = str((inp or {}).get('command') or '')
    if not any(k in cmd for k in (*REMOTE, 'device', 'tailscale')):
        return None
    off = names(root)
    return refuse(cmd, aliases(off)) if off else None


def blocked(name: str, dev: dict | None = None, root=None) -> str | None:
    """`run device ssh|copy NAME`: why it is refused, or None."""
    off = names(root)
    if not off:
        return None
    reach = aliases(off)
    for x in (name, *((dev or {}).get(k) for k in ('host', 'alias'))):
        if x and str(x).lower() in reach:
            return f'{name} is marked off limits ([devices] off_limits): a person is using it; leave its check in Needs you'
    return None


def brief_line(off: list[str]) -> str:
    """The line every brief gets; '' when no device is off limits."""
    if not off:
        return ''
    return (f'Off-limits devices: {", ".join(off)}. A person is using them: never ssh to, copy to, launch on or '
            'screenshot them, by any name or address. A check only such a device can do stays in Needs you for the '
            'person (a skipped check `--by device`); the run refuses ssh, scp and rsync to them.')


def hook_main(argv: list[str]) -> int:
    """`fence-devices [ROOT]`: the PreToolUse hook of control sessions; the tool call as JSON on stdin."""
    import sys
    try:
        ev = json.load(sys.stdin)
        why = guard(ev.get('tool_name', ''), ev.get('tool_input') or {}, argv[0] if argv else None)
    except Exception:  # noqa: BLE001 - a broken hook must not stop work
        return 0
    if why:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                 'permissionDecisionReason': why}}))
    return 0


def add_brief(core: str, root) -> str:
    """F854: the control brief with the off-limits line, when any device is off limits."""
    return f'{core.rstrip()}\n\n{off}\n' if (off := brief_line(names(root))) else core


def pre_tool_use(command_text, cmd: list[str], root) -> list[dict]:
    """F854: the PreToolUse hook that fences off-limits devices."""
    return [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': command_text([*cmd, 'fence-devices', str(root)])}]}]
