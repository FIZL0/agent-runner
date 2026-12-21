"""B1194: a research (R) or concept (K) task whose text asks for a page the person picks on (a concept page, pick
buttons) ticks only with that page filed; and a ready item shows the pictures its task added.

R52 asked for icon designs on a concept page with pick buttons and landed only SVGs under docs/img: its Ready card
showed nothing to see or pick. `refusal` sends such a task back; `ready_shots` copies the pictures a task added into
the ready item's ask file (<notes>/asks/ready-ID.json) so its card shows them."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ASKS = re.compile(r'concept[- ]page|pick(?:ing)? buttons?|page (?:of|with) (?:the )?options|options? page|'
                  r'publish(?:es|ed)? (?:a |an |the )?(?:concept|artifact|page)', re.I)
PICTURES = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg')
MAX_SHOTS = 12


def asks_page(text: str) -> bool:
    """Whether a task's text asks for a page the person looks at and picks on."""
    return bool(ASKS.search(text or ''))


def task_text(tid: str, c) -> str:
    """The plan line of task `tid` (TODO.md, then DONE.md); '' when none."""
    from agent_runner.plan_concepts import iter_tasks, lines
    for f in (c.todo, c.done):
        try:
            for _, _, i, rest, _ in iter_tasks(lines(f)):
                if i == tid:
                    return rest
        except (OSError, SystemExit, AttributeError):
            continue
    return ''


def refusal(a, c, text: str | None = None, prog: str = 'run done') -> str | None:
    """Why `done` will not tick R/K task `a.id` whose text asks for a page, when no page was filed; else None."""
    if getattr(a, 'blocked', None) or not re.match(r'[RK]\d', a.id or ''):
        return None
    text = task_text(a.id, c) if text is None else text
    if not asks_page(text):
        return None
    from agent_runner import plan_concepts
    if getattr(a, 'artifact', None) or getattr(a, 'ready_link', None) or plan_concepts.concept(a.id):
        return None
    try:
        if c.notes('concepts', f'{a.id}.html').is_file():
            return None
    except (OSError, AttributeError):
        pass
    return (f'{prog}: {a.id} asks for a page the person sees and picks on, and none was filed. Publish it '
            f'(`{prog.split()[0]} publish-page <the page>`, or file a concept with `plan concept`), then give '
            f'`--artifact <its url>`, or --ready with --ready-link. Nothing ticked.')


def added_pictures(cwd, base: str = 'main') -> list[str]:
    """The pictures the branch in `cwd` added since `base`, repo-relative."""
    try:
        out = subprocess.run(['git', 'diff', '--name-only', '--diff-filter=A', f'{base}...HEAD'], cwd=cwd,
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [p for p in out.splitlines() if Path(p).suffix.lower() in PICTURES]


def ready_shots(c, tid: str, cwd, files: list[str] | None = None) -> list[dict]:
    """Copy the pictures task `tid` added into <notes>/asks/ready-ID/ and name them in ready-ID.json's shots, unless
    that ask file exists already (the task wrote its own). The shots written."""
    files = added_pictures(cwd) if files is None else files
    f = c.notes('asks', f'ready-{tid}.json')
    if not files or f.exists():
        return []
    d = f.with_suffix('')
    d.mkdir(parents=True, exist_ok=True)
    shots = []
    for i, p in enumerate(files[:MAX_SHOTS]):
        src = Path(cwd) / p
        if not src.is_file():
            continue
        name = f'{i + 1}-{src.name}'
        shutil.copyfile(src, d / name)
        shots.append({'file': f'{d.name}/{name}', 'caption': p})
    if shots:
        f.write_text(json.dumps({'shots': shots}), encoding='utf-8')
    return shots
