"""F726: projects that live on another machine, and the ssh host that reaches each, so a control session asked about
one checks here before it searches this machine's disk.

Kept per machine in <config>/project_hosts.json: {"iFizBox": {"machine": "ryha", "ssh": "omarchy-desktop",
"path": "~/repos/iFizBox"}}. Status prints them as one line: 'Projects elsewhere: iFizBox on ryha (ssh
omarchy-desktop, ~/repos/iFizBox)'.

    agent-runner hosts                       list them
    agent-runner hosts add NAME --machine M --ssh HOST [--path P]
    agent-runner hosts remove NAME
    agent-runner hosts scan [SSH_HOST]       find projects (*/.runner under ~/repos and ~) over ssh
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def path() -> Path:
    from agent_runner.home import config_dir
    return config_dir() / 'project_hosts.json'


def load(p: Path | None = None) -> dict[str, dict]:
    try:
        d = json.loads((p or path()).read_text())
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def save(d: dict, p: Path | None = None) -> None:
    p = p or path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d, indent=2, sort_keys=True) + '\n')
    os.replace(tmp, p)


def words(name: str, v: dict) -> str:
    how = ', '.join(x for x in (f'ssh {v["ssh"]}' if v.get('ssh') else '', v.get('path') or '') if x)
    if not v.get('machine'):
        how = how.removeprefix(f'ssh {v.get("ssh")}').lstrip(', ')
        return f'{name} by ssh {v.get("ssh")}' + (f' ({how})' if how else '')
    return f'{name} on {v["machine"]}' + (f' ({how})' if how else '')


def line(d: dict | None = None) -> str:
    """The status line; '' with none recorded."""
    d = load() if d is None else d
    return 'Projects elsewhere: ' + ' · '.join(words(k, d[k]) for k in sorted(d, key=str.lower)) if d else ''


def main(argv: list[str]) -> int:
    d = load()
    if not argv or argv[0] in ('list', 'ls'):
        print(line(d) or 'No projects on other machines recorded: hosts add NAME --machine M --ssh HOST')
        print('Reach a listed project with `ssh HOST`; search this machine only for one not listed. '
              'Told where one is: hosts add NAME --machine M --ssh HOST [--path P]')
        return 0
    if argv[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return 0
    if argv[0] == 'scan':  # F770
        from agent_runner import hosts
        return hosts.main(argv[1:])
    if argv[0] == 'remove' and len(argv) == 2:
        if d.pop(argv[1], None) is None:
            print(f'hosts: no project {argv[1]} recorded', file=sys.stderr)
            return 1
        save(d)
        return 0
    if argv[0] == 'add' and len(argv) >= 2:
        v, rest = {}, argv[2:]
        while rest:
            k = rest.pop(0)
            if k not in ('--machine', '--ssh', '--path') or not rest:
                print(f'hosts: unknown or empty option {k}', file=sys.stderr)
                return 2
            v[k[2:]] = rest.pop(0)
        if not (v.get('machine') or v.get('ssh')):
            print('hosts add: give --machine or --ssh', file=sys.stderr)
            return 2
        if v.get('ssh') and v.get('path', '').startswith('~'):  # F770: ~ is the remote home, not this one
            from agent_runner import hosts
            try:
                v['path'] = hosts.resolve_path(v['ssh'], v['path'])
            except Exception as e:  # noqa: BLE001
                print(f'hosts add: could not resolve {v["path"]} on {v["ssh"]} ({e}); kept as given', file=sys.stderr)
        d[argv[1]] = v
        save(d)
        print(words(argv[1], v))
        return 0
    print(__doc__, file=sys.stderr)
    return 2
