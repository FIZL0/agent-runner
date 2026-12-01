"""Goal mode (F606, concept K35 option B): a Goal is an outcome a person states once; a goal agent queues the
tasks toward it and checks devices until it is met. This module holds the goal's own data and words: the goals
file under .runner, the review setting read from the goal's wording, the first tasks of a parity goal (be like an
original), the `/goal <text>` chat command and the control session's suggestion on goal-shaped asks. The loop,
Runner Home's Goal button and the chat wiring call into it."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

GOALS_FILE = 'goals.json'
SUGGEST_OPTIONS = ['Make it a goal', 'Just queue tasks']

_SHOW_FIRST = re.compile(r"\b(show me (it |them |that )?(first|before)|before merg|let me (see|check|review)|"
                         r"(i|i'll|i will) review|ask (me )?before merg|don'?t merge)", re.I)
_NO_REVIEW = re.compile(r"\b(merge (it )?(right away|directly|without (asking|review))|no review)\b", re.I)
_PARITY = re.compile(r"\b(like|same as|parity with|clone of|copy of|match(es|ing)?)\s+(?P<ref>[\w./:-][\w ./:-]{0,60})"
                     r"|\breverse[- ]engineer(ing)?\s+(?P<ref2>[\w./:-][\w ./:-]{0,60})", re.I)


def review_from_wording(text: str) -> str | None:
    """'show' when the wording asks to see the work before it merges, 'merge' when it asks for no review,
    None to follow the project's merge settings."""
    if _SHOW_FIRST.search(text or ''):
        return 'show'
    if _NO_REVIEW.search(text or ''):
        return 'merge'
    return None


def parity_reference(text: str) -> str | None:
    """The original a parity goal is to match ('I want this to be like X', 'reverse engineer X'), or None."""
    m = _PARITY.search(text or '')
    if not m:
        return None
    ref = (m.group('ref') or m.group('ref2') or '').strip(' .,')
    ref = re.split(r'\s+(?:but|and then|so that|with|before|,)\s', ref, maxsplit=1)[0].strip(' .,')
    return ref or None


def goal_shaped(text: str) -> bool:
    """True when an ask reads as a goal, so the control session offers one DECIDE: Make it a goal / Just queue tasks."""
    t = (text or '').lower()
    return bool(parity_reference(t) and re.search(r'\b(want|make|build|be|reverse)', t)) \
        or bool(re.search(r'\b(until|keep going till|goal is|end result)\b', t))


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
    """Starts a goal: kept in the goals file with its review setting (set, else read from its wording, else the
    project's) and, for a parity goal, its first tasks to queue."""
    text = ' '.join((text or '').split())
    if not text:
        raise ValueError('a goal needs its text')
    goals = load(runner_dir)
    gid = f'G{1 + max((int(g["id"][1:]) for g in goals if str(g.get("id", ""))[1:].isdigit()), default=0)}'
    ref = parity_reference(text)
    goal = {'id': gid, 'text': text, 'started': now if now is not None else time.time(), 'state': 'open',
            'review': review or review_from_wording(text), 'reference': ref,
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
            if task and task not in g['tasks']:
                g['tasks'].append(task)
            save(runner_dir, goals)
            return g
    return None


def open_goals(runner_dir: Path) -> list[dict]:
    return [g for g in load(runner_dir) if g.get('state') == 'open']
