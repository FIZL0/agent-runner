"""F606b: the Goal button's actions on Home (goals are `goal.py`'s, kept in the run's notes folder).

    goal_new(text)   start a goal from its text (`goal.new_goal`); answers the goal
    goal_list()      the open goals, each with its tasks: [{id, text, review, tasks: [{id, title}]}]
"""
from __future__ import annotations

from pathlib import Path

from agent_runner import goal
from agent_runner import state as S
from agent_runner import ui_model as U


def _dir() -> Path:
    return Path(S.C.notes())


def _titles() -> dict:
    try:
        from agent_runner import plan
        return plan.titles(S.C.done, S.C.todo)
    except Exception:  # noqa: BLE001 - a goal's task with no title still shows by its id
        return {}


def goal_view(g: dict, titles: dict) -> dict:
    tasks = list(g.get('tasks') or []) + [s['task'] for s in g.get('steps') or [] if s.get('task')]
    seen = list(dict.fromkeys(tasks))
    return {'id': g.get('id', ''), 'text': g.get('text', ''), 'review': g.get('review'),
            'tasks': [{'id': t, 'title': titles.get(t, '')} for t in seen]}


def goal_new(text: str = '') -> dict:
    if not isinstance(text, str) or not text.strip():
        return {'ok': False, 'code': 2, 'out': 'Say what the goal is', 'argv': []}
    try:
        g = goal.new_goal(_dir(), text)
    except (OSError, ValueError) as e:
        return {'ok': False, 'code': 1, 'out': f'Goal not started: {e}', 'argv': []}
    return {'ok': True, 'code': 0, 'out': f'Goal {g["id"]} started', 'argv': [], 'goal': goal_view(g, {})}


def goal_list() -> dict:
    titles = _titles()
    return {'ok': True, 'code': 0, 'out': '', 'argv': [],
            'goals': [goal_view(g, titles) for g in goal.open_goals(_dir())]}


U.ACTIONS.update({'goal_new': goal_new, 'goal_list': goal_list})
