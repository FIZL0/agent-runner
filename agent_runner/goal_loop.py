"""Goal mode in the loop (F606a): once a tick, a goal agent per open Goal (goal.py) queues the goal's steps as tasks
with `plan add`, adopts tasks a session filed toward it (their text starts 'Goal G<n>:'), and, once every task of the
goal is done, queues one device check; when that check is done, the goal is met. A goal whose review setting
(goal.review_for) is 'show' holds its tasks' merges until a person OKs them (approve)."""
from __future__ import annotations

from pathlib import Path

from agent_runner import goal as G, plan as P

CHECK = 'check'  # the step kind of the goal's last task: the device check


def prefix(gid: str) -> str:
    """The words a goal's task starts with, so a session filing more steps toward the goal names it."""
    return f'Goal {gid}:'


def _items(todo: str, done: str) -> tuple[dict[str, str], set[str]]:
    """(open task id -> its line, done task ids) of the plan."""
    open_, closed = {}, set()
    for path in (todo, done):
        for line in P.lines(path):
            m = P.ITEM.match(line)
            if not m or m.group(1):
                continue
            tid = m.group(3).rstrip('.')
            if m.group(2) == 'x':
                closed.add(tid)
            else:
                open_[tid] = line
    return open_, closed - set(open_)


def _check_text(g: dict) -> str:
    return (f'{prefix(g["id"])} check on the devices that the goal is met: "{g["text"]}". Run the app on each '
            f'device the project has, compare with the goal, and file what is still missing as tasks starting '
            f'"{prefix(g["id"])}"; done --result fixed only when nothing is missing')


def _first_text(g: dict) -> str:
    return (f'{prefix(g["id"])} plan the tasks toward the goal "{g["text"]}" and file each with plan add, its '
            f'text starting "{prefix(g["id"])}"')


def step(runner_dir: Path, g: dict, todo: str, done: str, add=P.add) -> str:
    """One goal agent's pass on goal `g`: what it did ('queued <id>', 'met', or '')."""
    gid = g['id']
    open_, closed = _items(todo, done)
    said = []
    for tid, line in open_.items():  # tasks filed toward the goal by its sessions
        if prefix(gid) in line and tid not in g.get('tasks', []):
            g = G.mark(runner_dir, gid, task=tid) or g
    steps = g.get('steps') or []
    if not steps and not g.get('tasks'):
        steps = [{'kind': 'R', 'text': _first_text(g), 'task': None}]
    for s in steps:
        if not s.get('task'):
            s['task'] = add(s['kind'], s['text'] if s['text'].startswith(prefix(gid)) else f'{prefix(gid)} {s["text"]}')
            said.append(f'queued {s["task"]}')
            g = G.mark(runner_dir, gid, steps=steps, task=s['task']) or g
    tasks = g.get('tasks', [])
    if said or any(t not in closed for t in tasks):
        return ', '.join(said)
    chk = g.get(CHECK)
    if chk and len(tasks) > g.get('check_at', 0):  # the check filed what is missing: check again once it is done
        chk = None
    if not chk:
        chk = add('R', _check_text(g))
        G.mark(runner_dir, gid, **{CHECK: chk}, task=chk)
        G.mark(runner_dir, gid, check_at=len(tasks) + 1)
        return f'queued {chk}'
    if chk in closed:
        G.mark(runner_dir, gid, state='met')
        return 'met'
    return ''


def tick(runner_dir: Path, todo=None, done=None, add=P.add, log=print) -> list[str]:
    """Every open goal's agent, once: queues its steps, its check, marks it met. Lines it logged."""
    out = []
    todo, done = P.ensure(todo, done)
    for g in G.open_goals(runner_dir):
        try:
            if said := step(runner_dir, g, todo, done, add):
                out.append(f'goal {g["id"]}: {said}')
        except (OSError, ValueError, SystemExit) as e:
            out.append(f'goal {g["id"]}: {e}')
    if any('queued' in line for line in out):
        _commit_plan(todo, done, ', '.join(out))
    for line in out:
        log(line)
    return out


def _commit_plan(todo: str, done: str, said: str) -> None:
    """B1004: commit the goal agent's plan adds like a CLI `plan add` in the main checkout does (plan._commit): an
    uncommitted TODO.md there holds every merge."""
    import subprocess
    top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=Path(todo).parent, capture_output=True,
                         text=True)
    if top.returncode == 0 and top.stdout.strip():
        P._commit(Path(top.stdout.strip()), [Path(todo), Path(done)], said[:70])


def goal_of(runner_dir: Path, tid: str) -> dict | None:
    """The open goal task `tid` is part of, or None."""
    return next((g for g in G.listed_goals(runner_dir) if tid in g.get('tasks', [])), None)  # F622: paused too


def holds_merge(runner_dir: Path, tid: str, project_review: str, held: tuple | None = None) -> bool:
    """True when task `tid` merges only after a person OKs it: its goal's review setting is 'show' and it is not
    approved yet. `held` (task, slot, session id) is kept on the goal, for the loop to merge it once approved."""
    g = goal_of(runner_dir, tid)
    if not g or G.review_for(g, project_review) != 'show' or tid in g.get('approved', []):
        return False
    if held:
        rows = [h for h in g.get('held', []) if h[0] != tid] + [list(held)]
        G.mark(runner_dir, g['id'], held=rows)
    return True


def approve(runner_dir: Path, tid: str) -> bool:
    """A person OKs a goal task's work: it merges on the loop's next tick."""
    g = goal_of(runner_dir, tid)
    if not g:
        return False
    G.mark(runner_dir, g['id'], approved=sorted({*g.get('approved', []), tid}))
    return True


def approved_merges(runner_dir: Path) -> list[tuple[str, int, str]]:
    """Held merges a person has OKed since, taken off their goal: (task, slot, session id) each, to merge now."""
    out = []
    for g in G.listed_goals(runner_dir):
        held = g.get('held', [])
        go = [h for h in held if h[0] in g.get('approved', [])]
        if go:
            G.mark(runner_dir, g['id'], held=[h for h in held if h not in go])
            out += [(h[0], int(h[1]), h[2]) for h in go]
    return out


def held_ids(runner_dir: Path) -> list[str]:
    return [h[0] for g in G.listed_goals(runner_dir) for h in g.get('held', [])]



MERGE, NOT_YET = 'Merge', 'Not yet'  # F609: the answers of a held goal task's card under Needs you


def held_rows(runner_dir: Path) -> list[dict]:
    """F609: the goal tasks held for a person's OK, for the run page: task, goal id and goal text each."""
    return [{'task': h[0], 'goal': g['id'], 'text': g.get('text', '')}
            for g in G.listed_goals(runner_dir) for h in g.get('held', []) if h[0] not in g.get('approved', [])]


def held_cards(runner_dir: Path) -> list[dict]:
    """F609: a Needs you card per held goal task: a question a person answers with Merge or Not yet."""
    return [{'id': r['task'], 'label': 'DECIDE', 'goal': r['goal'],
             'what': f'Merge {r["task"]}, done toward goal {r["goal"]} "{r["text"]}", now that you have seen it?',
             'answers': [MERGE, NOT_YET]} for r in held_rows(runner_dir)]


def answer_held(runner_dir: Path, tid: str, text: str) -> str:
    """F609: a person's answer to a held goal task's card: Merge OKs it (`approve`; it merges on the loop's next
    tick), anything else keeps it held. What happened, in words for the person."""
    if tid not in held_ids(runner_dir):
        return f'{tid} is not held for a goal'
    if text.strip().casefold() == MERGE.casefold():
        approve(runner_dir, tid)
        return f'{tid} merges on the run\'s next tick'
    return f'{tid} stays held until you say Merge'
