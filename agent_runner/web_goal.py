"""F606b: the Goal button's actions on Home (goals are `goal.py`'s, kept in the run's notes folder).

    goal_new(text)   start a goal from its text (`goal.new_goal`); answers the goal
    goal_list()      the open and paused goals, each with its state and tasks: [{id, text, review, state, tasks: [{id, title}]}]
    goal_pause(id), goal_resume(id), goal_delete(id)   F622: stop a goal for a while, or remove it and its tasks not started
"""
from __future__ import annotations

from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import plan_drop
from agent_runner import goal
from agent_runner import state as S
from agent_runner import ui_model as U


def _dir() -> Path:
    return Path(S.C.notes())


def _titles() -> dict:
    try:
        from agent_runner import plan
        return plan_concepts.titles(S.C.done, S.C.todo)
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
            'goals': [{**goal_view(g, titles), 'state': g.get('state', 'open'), 'lead': goal_lead(g)} for g in goal.listed_goals(_dir())]}


# --- F622: Pause, Resume and Delete on each goal ----------------------------------------------------------------

def _said(ok: bool, out: str) -> dict:
    return {'ok': ok, 'code': 0 if ok else 1, 'out': out, 'argv': []}


def goal_pause(id: str = '') -> dict:  # noqa: A002 - the page sends {id}
    g = goal.pause(_dir(), id)
    return _said(True, f'Goal {id} paused: it files no tasks and its tasks wait') if g else _said(False, f'No goal {id}')


def goal_resume(id: str = '') -> dict:  # noqa: A002
    g = goal.resume(_dir(), id)
    return _said(True, f'Goal {id} resumed') if g else _said(False, f'No goal {id}')


def _started(tid: str) -> bool:
    """A task that has started: a session has its task/<ID> branch, or a person took it."""
    try:
        from agent_runner import sched
        if tid in sched.taken():
            return True
        return S.git('rev-parse', '--verify', '-q', f'refs/heads/task/{tid}').returncode == 0
    except Exception:  # noqa: BLE001 - unsure: keep the task
        return True


def _open_ids() -> set[str]:
    from agent_runner import plan
    return {t.rstrip('.') for _, box, t, _, _ in plan.iter_tasks(plan.lines(S.C.todo)) if box != 'x'}


def _drop(tid: str) -> None:
    from agent_runner import plan
    plan_drop.drop(tid, 'its goal was deleted', S.C.todo, S.C.done)


def goal_delete(id: str = '') -> dict:  # noqa: A002
    try:
        r = goal.delete(_dir(), id, _open_ids(), _started, _drop)
    except (OSError, ValueError, SystemExit) as e:
        return _said(False, f'Goal {id} not deleted: {e}')
    if r is None:
        return _said(False, f'No goal {id}')
    dropped, kept = r
    return _said(True, f'Goal {id} deleted' + (f', dropped {", ".join(dropped)}' if dropped else '')
                 + (f'; {", ".join(kept)} stay' if kept else ''))


U.ACTIONS.update({'goal_new': goal_new, 'goal_list': goal_list,
                  'goal_pause': goal_pause, 'goal_resume': goal_resume, 'goal_delete': goal_delete})


# --- F629: the Goals tab: each goal's chat, and rewording a goal -----------------------------------------------

def goal_lead(g: dict) -> str:
    """The first lines of a goal's chat: which goal it is about, its state and tasks, and how the control session
    changes it (reword, split, re-aim) in the goals file."""
    tasks = goal.task_ids(g)
    path = goal.goals_path(_dir())
    return (f'About goal {g.get("id", "")} ("{g.get("text", "")}"), {g.get("state", "open")}'
            + (f', its tasks: {", ".join(tasks)}' if tasks else ', no tasks yet') + '.\n'
            f'The goals file is {path}: to reword or re-aim this goal, change its "text" there; to split it, add a '
            f'goal for each part (`/goal <text>` in this chat starts one) and then set this one\'s "state" to '
            f'"dropped". Change only goal {g.get("id", "")} unless I say otherwise.')


# --- F640: watchers in the Goals tab: list, add, pause/resume, remove, and a chat with each --------------------------

def watcher_lead(w: dict) -> str:
    """The first lines of a watcher's chat: which watcher, its settings, and how the control session changes it."""
    from agent_runner import watcher as WA
    return (f'About watcher {w["id"]} ("{w.get("text", "")}"), {w.get("state", "open")}: {WA.describe(w)}.\n'
            f'The watchers file is {WA.path(_dir())}: to change it, edit its "text", "mode" (check, agent, timer), '
            f'"check", "every" (minutes), "then" (notify, task), "keep" or "cap" there, or `watch rm {w["id"]}` and '
            f'`watch add` a new one. Change only watcher {w["id"]} unless I say otherwise.')


def watcher_list() -> dict:
    from agent_runner import watcher as WA
    return {'ok': True, 'code': 0, 'out': '', 'argv': [],
            'watchers': [{'id': w['id'], 'text': w.get('text', ''), 'state': w.get('state', 'open'),
                          'why': w.get('why', ''), 'mode': w.get('mode'), 'about': WA.describe(w),
                          'last': w.get('last'), 'lead': watcher_lead(w)} for w in WA.listed(_dir())]}


def watcher_new(text: str = '', check: str = '', mode: str = 'agent', then: str = 'notify', every=None, cap=None,
                keep=False) -> dict:
    from agent_runner import watcher as WA
    try:  # F641: every, cap and keep from the + Watcher form; empty takes the default
        every = float(every) if str(every or '').strip() else WA.EVERY
        cap = int(cap) if str(cap or '').strip() else WA.CAP
        w = WA.add(_dir(), text, mode=mode, check=(check or '').strip(), then=(then or 'notify').strip(), every=every,
                   cap=cap, keep=bool(keep))
    except (OSError, ValueError) as e:
        return _said(False, f'No watcher: {e}')
    return _said(True, f'Watcher {w["id"]} added')


def watcher_pause(id: str = '') -> dict:  # noqa: A002
    from agent_runner import watcher as WA
    return _said(True, f'Watcher {id} paused') if WA.pause(_dir(), id) else _said(False, f'No watcher {id}')


def watcher_resume(id: str = '') -> dict:  # noqa: A002
    from agent_runner import watcher as WA
    return _said(True, f'Watcher {id} resumed') if WA.resume(_dir(), id) else _said(False, f'No watcher {id}')


def watcher_delete(id: str = '') -> dict:  # noqa: A002
    from agent_runner import watcher as WA
    return _said(True, f'Watcher {id} deleted') if WA.remove(_dir(), id) else _said(False, f'No watcher {id}')


U.ACTIONS.update({'watcher_list': watcher_list, 'watcher_new': watcher_new, 'watcher_pause': watcher_pause,
                  'watcher_resume': watcher_resume, 'watcher_delete': watcher_delete})
