"""F579: the run picker lists every project that uses agent-runner on this machine (Runner Home's projects),
not only those whose run is up, each marked running, idle or not running."""
from __future__ import annotations

from pathlib import Path


def known_projects() -> list[Path]:
    """Every project Runner Home lists (its registry plus the scanned folders); [] when it cannot be read."""
    try:
        from agent_runner import home
        return home.projects()
    except (OSError, ValueError, KeyError, TypeError, ImportError):
        return []


def state_words(run: dict) -> str:
    """running (a slot has a task), idle (up, nothing running) or (not running)."""
    if not (run or {}).get('up'):
        return '(not running)'
    return 'running' if any((run.get('running') or {}).values()) else 'idle'


def with_known(rows: list[dict], known, here: Path | None, info) -> list[dict]:
    """`rows` (the runs up) plus a row for each `known` project not among them nor `here`; up ones first, by name."""
    rows = list(rows)
    seen = {Path(r['root']).resolve() for r in rows} | ({Path(here).resolve()} if here is not None else set())
    for root in known:
        root = Path(root)
        if not root.is_dir():  # F865d: a known project whose folder is gone (a deleted demo) is left out
            continue
        if root.resolve() not in seen:
            seen.add(root.resolve())
            rows.append({'root': root, 'name': root.name, 'run': info(root) or {}, 'here': False})
    return sorted(rows, key=lambda r: (not (r['run'] or {}).get('up'), r['name'].lower(), str(r['root'])))
