"""F768/C110: merge health, finding the runs: the run.logs on this machine and on each ssh host."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from agent_runner.merge_health import TAIL, remote_held


def local_logs(home: Path | None = None) -> dict[str, Path]:
    home = home or Path.home()
    out = {}
    for pat in ('repos/*/.runner/run.log', '*/.runner/run.log'):
        for p in sorted(home.glob(pat)):
            out.setdefault(p.parent.parent.name, p)
    return out


def remote_logs(host: str, paths: list[str], run: Callable[[str, str], str]) -> dict[str, str]:
    """{project folder: the tail of its run.log} read over one ssh call."""
    if not paths:
        return {}
    script = '; '.join(f'echo "@@@ {p}"; tail -n {TAIL} "{p}/.runner/run.log" 2>/dev/null' for p in paths) + '; true'
    # B1307: a missing last log must not make the whole script exit 1 (ssh_run raises and every log is lost)
    out: dict[str, list[str]] = {}
    cur = None
    for ln in run(host, script).splitlines():
        if ln.startswith('@@@ '):
            cur = ln[4:].strip()
            out[cur] = []
        elif cur:
            out[cur].append(ln)
    return {k: '\n'.join(v) for k, v in out.items() if v}


def gather(run: Callable[[str, str], str] | None = None, log: Callable[[str], None] = print,
           home: Path | None = None, held: dict[str, list[dict]] | None = None) -> dict[str, str]:
    """{'<project> (<machine>)': run.log text} for every run here and on each known ssh host (scanned first).
    F884: held, when given, gets each remote run's host memory records (merge_health.remote_held)."""
    import socket
    from agent_runner import hosts, project_hosts as ph
    run = run or hosts.ssh_run
    out = {}
    me = socket.gethostname()
    for name, p in local_logs(home).items():
        try:
            out[f'{name} ({me})'] = '\n'.join(p.read_text(errors='replace').splitlines()[-TAIL:])
        except OSError as e:
            log(f'merge health: {p}: {e}')
    d = ph.load()
    for h in hosts.known_hosts(d):
        try:
            if added := hosts.scan(h, d, run):
                log(f'merge health: hosts scan {h} added {", ".join(added)}')
                ph.save(d)
            entries = {v['path']: (k, v.get('machine') or h) for k, v in d.items()
                       if v.get('ssh') == h and str(v.get('path', '')).startswith('/')}
            got = remote_logs(h, list(entries), run)
            recs = remote_held(h, run) if held is not None and got else []
            for path, text in got.items():
                k, machine = entries[path]
                out[f'{k} ({machine})'] = text
                if held is not None:
                    held[f'{k} ({machine})'] = recs
        except Exception as e:  # noqa: BLE001 - one host down must not stop the others
            log(f'merge health: {h}: {e}')
    return out
