"""Goal mode (F606, concept K35 option B): a Goal is an outcome a person states once; a goal agent queues the
tasks toward it and checks devices until it is met. This module holds the goal's own data and words: the goals
file under .runner, the review setting passed as `--review show|merge`, the first tasks of a parity goal (be like an
original), the `/goal <text>` chat command and the control session's suggestion on goal-shaped asks. The loop,
Runner Home's Goal button and the chat wiring call into it."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

GOALS_FILE = 'goals.json'
SUGGEST_OPTIONS = ['Make it a goal', 'Just queue tasks']

_REVIEW_FLAG = re.compile(r'^\s*--review[ =](show|merge)\b\s*', re.I)  # F676: the setting is passed, never guessed
# a whole app or product to match, not 'make the button look like the other one'
_PARITY = re.compile(r"\b(?:(?:this|it|ours|the app) (?:to )?be like|work(?:s)? (?:just )?like|same as|parity with|"
                     r"clone of)\s+(?P<ref>[\w./:-][\w ./:-]{0,60})"
                     r"|\breverse[- ]engineer(?:ing)?\s+(?P<ref2>[\w./:-][\w ./:-]{0,60})", re.I)


def review_flag(text: str) -> tuple[str | None, str]:
    """F676: (the review setting a leading `--review show|merge` passes, the text without it); (None, text) with
    none: the project's merge setting. The goal's wording ('show me first') is never read for it."""
    m = _REVIEW_FLAG.match(text or '')
    return (m[1].lower(), (text or '')[m.end():]) if m else (None, text or '')


def parity_reference(text: str) -> str | None:
    """The original a parity goal is to match ('I want this to be like X', 'reverse engineer X'), or None."""
    m = _PARITY.search(text or '')
    if not m:
        return None
    ref = (m.group('ref') or m.group('ref2') or '').strip(' .,')
    ref = re.split(r'\s*,|\s+(?:but|and then|so that|with|before)\s', ref, maxsplit=1)[0].strip(' .,')
    return ref or None


def goal_shaped(text: str) -> bool:
    """True when an ask reads as a goal, so the control session offers one DECIDE: Make it a goal / Just queue tasks."""
    t = (text or '').lower()
    return bool(parity_reference(t)) or bool(re.search(r'\b(keep going (till|until)|the goal is)\b', t))


def suggest_decide(text: str) -> str:
    """The DECIDE line the control session puts to the person on a goal-shaped ask."""
    what = ' '.join((text or '').split())[:60]
    return f'DECIDE: Run "{what}" as a goal that queues and checks tasks until it is met? ' \
           f'[{SUGGEST_OPTIONS[0]} (recommended) / {SUGGEST_OPTIONS[1]}]'


def chat_command(line: str) -> str | None:
    """The goal's text when a chat line is `/goal <text>`, else None."""
    m = re.match(r'\s*/goal(?:\s+(.*))?$', line or '', re.S)
    if not m:
        return None
    return (m.group(1) or '').strip() or None


def parity_steps(reference: str) -> list[tuple[str, str]]:
    """The first tasks of a parity goal, as (kind, text): the original kept as reference, its behaviour and its
    device screens mapped into spec files, side-by-side tests, then a cost estimate once the mapping is known."""
    r = reference
    return [
        ('R', f'Goal parity with {r}: keep the original as reference (how to run it, its version, screenshots) '
              f'under spec/reference/'),
        ('R', f'Goal parity with {r}: reverse-engineer its behaviour and map each screen on the devices into '
              f'spec files under spec/, one file per area'),
        ('T', f'Goal parity with {r}: side-by-side tests that run the original and ours on the same input and '
              f'compare, one per spec file'),
        ('R', f'Goal parity with {r}: estimate the cost (tasks, hours, usage) of the remaining work from the '
              f'mapping, and post it on the goal'),
    ]


# --- the goals file ------------------------------------------------------------------------------------------------

def goals_path(runner_dir: Path) -> Path:
    return Path(runner_dir) / GOALS_FILE


def load(runner_dir: Path) -> list[dict]:
    try:
        data = json.loads(goals_path(runner_dir).read_text())
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def save(runner_dir: Path, goals: list[dict]) -> None:
    p = goals_path(runner_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(goals, indent=1))
    tmp.replace(p)


def new_goal(runner_dir: Path, text: str, *, review: str | None = None, now: float | None = None) -> dict:
    """Starts a goal: kept in the goals file with its review setting (passed, or a leading `--review show|merge`
    in `text`, else the project's) and, for a parity goal, its first tasks to queue."""
    flag, text = review_flag(text)
    review = review or flag
    text = ' '.join((text or '').split())
    if not text:
        raise ValueError('a goal needs its text')
    goals = load(runner_dir)
    gid = f'G{1 + max((int(g["id"][1:]) for g in goals if str(g.get("id", ""))[1:].isdigit()), default=0)}'
    ref = parity_reference(text)
    goal = {'id': gid, 'text': text, 'started': now if now is not None else time.time(), 'state': 'open',
            'review': review, 'reference': ref,
            'steps': [{'kind': k, 'text': t, 'task': None} for k, t in parity_steps(ref)] if ref else [],
            'tasks': []}
    goals.append(goal)
    save(runner_dir, goals)
    return goal


def review_for(goal: dict, project_review: str) -> str:
    """The review setting a goal's task follows: the goal's own, else the project's merge setting."""
    return goal.get('review') or project_review


def mark(runner_dir: Path, gid: str, **changes) -> dict | None:
    """Changes a goal (state 'met' or 'dropped', a task id added under 'tasks') and saves it."""
    goals = load(runner_dir)
    for g in goals:
        if g.get('id') == gid:
            task = changes.pop('task', None)
            g.update(changes)
            if task and task not in g.setdefault('tasks', []):
                g['tasks'].append(task)
            save(runner_dir, goals)
            return g
    return None


def open_goals(runner_dir: Path) -> list[dict]:
    return [g for g in load(runner_dir) if g.get('state') == 'open']


# --- F622: pause, resume and delete a goal --------------------------------------------------------------------------

PAUSED = 'paused'


def listed_goals(runner_dir: Path) -> list[dict]:
    """The goals a person still sees: open and paused ones."""
    return [g for g in load(runner_dir) if g.get('state') in ('open', PAUSED)]


def task_ids(g: dict) -> list[str]:
    """A goal's tasks: the ones filed toward it and its steps'."""
    return list(dict.fromkeys([*(g.get('tasks') or []), *(s['task'] for s in g.get('steps') or [] if s.get('task'))]))


def pause(runner_dir: Path, gid: str) -> dict | None:
    """Pauses an open goal: it files no new tasks (the loop ticks open goals only) and its tasks are held."""
    g = next((x for x in load(runner_dir) if x.get('id') == gid), None)
    if not g or g.get('state') not in ('open', PAUSED):
        return None
    return mark(runner_dir, gid, state=PAUSED)


def resume(runner_dir: Path, gid: str) -> dict | None:
    """Opens a paused goal again: it files tasks and its tasks start as before."""
    g = next((x for x in load(runner_dir) if x.get('id') == gid), None)
    if not g or g.get('state') not in ('open', PAUSED):
        return None
    return mark(runner_dir, gid, state='open')


def paused_task_ids(runner_dir: Path) -> set[str]:
    """The tasks of paused goals: the run starts none of them until the goal is resumed."""
    return {t for g in load(runner_dir) if g.get('state') == PAUSED for t in task_ids(g)}


def delete(runner_dir: Path, gid: str, open_ids, started, drop) -> tuple[list[str], list[str]] | None:
    """Removes goal `gid` from the goals file and drops its open tasks that have not started (`drop(tid)`); tasks
    running (`started(tid)`) or already merged (not in `open_ids`) stay. (dropped, kept), or None: no such goal."""
    goals = load(runner_dir)
    g = next((x for x in goals if x.get('id') == gid), None)
    if g is None:
        return None
    dropped, kept = [], []
    for t in task_ids(g):
        if t in open_ids and not started(t):
            drop(t)
            dropped.append(t)
        else:
            kept.append(t)
    save(runner_dir, [x for x in load(runner_dir) if x.get('id') != gid])  # once its tasks are dropped
    return dropped, kept
