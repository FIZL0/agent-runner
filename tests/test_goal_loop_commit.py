"""B1004: a goal agent's plan add in the main checkout commits at once, so git status stays clean and merges land."""
import subprocess
import sys
import tempfile
from pathlib import Path

from _check import FAILED, check

from agent_runner import goal, goal_loop as GL, plan as P

with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / 'repo'
    (repo / 'plan').mkdir(parents=True)

    def g(*a):
        return subprocess.run(['git', *a], cwd=repo, capture_output=True, text=True)

    g('init', '-q', '-b', 'main')
    g('config', 'user.email', 't@t')
    g('config', 'user.name', 't')
    g('config', 'commit.gpgsign', 'false')
    todo, done = repo / 'plan' / 'TODO.md', repo / 'plan' / 'DONE.md'
    todo.write_text('# TODO\n\n### Next\n\n')
    done.write_text('# DONE\n\n')
    g('add', '.')
    g('commit', '-qm', 'init')
    runner = Path(d) / 'notes'
    runner.mkdir()
    goal.new_goal(runner, 'Make the app faster')
    said = GL.tick(runner, str(todo), str(done), add=lambda k, t: P.add(k, t, todo=str(todo), done=str(done)),
                   log=lambda s: None)
    check(said and 'queued' in said[0], f'goal queued a task: {said}')
    st = g('status', '--porcelain').stdout
    check(st == '', f'main checkout clean after the goal agent queued a task: {st!r}')
    check('plan: goal' in g('log', '-1', '--format=%s').stdout, 'committed as a plan edit')
    # a task merge right after lands
    g('checkout', '-qb', 'task/X1')
    (repo / 'x.txt').write_text('x\n')
    g('add', 'x.txt')
    g('commit', '-qm', 'X1 work')
    g('checkout', '-q', 'main')
    check(g('merge', '-q', '--no-edit', 'task/X1').returncode == 0, 'task merge lands')

sys.exit(1 if FAILED else 0)
