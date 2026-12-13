"""B1127: the git fence lets a slot write its own task journal in an external plan clone ([plan] repo), and a
combined task's journal too, but no other task's folder and nothing else in the plan clone."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests._check import check, eq, report, TMP_ROOT  # noqa: E402
from agent_runner import tools  # noqa: E402


def test_fence_journal():
    tmp = Path(tempfile.mkdtemp(dir=TMP_ROOT))
    runs = tmp / 'runs'  # the slots folder; the plan clone sits beside the slots, as ~/runs/agent-lab/plan
    own, plan = runs / 's1', runs / 'plan'
    jdir = plan / 'journal'
    root, notes = tmp / 'repo', tmp / 'repo' / '.runner'
    for d in (own, jdir, notes):
        d.mkdir(parents=True)
    subprocess.run(['git', 'init', '-q', '-b', 'task/B7', str(own)], check=True)
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(root)], check=True)
    (notes / 'slot1.prompt').write_text('# brief\n\n## Combined tasks: T3, F4 (with B7)\n\nwork\n')

    fj = lambda p, task='B7': tools.fence('Write', {'file_path': str(p)}, own, own, root, runs, notes, True,
                                          journal=jdir, task=task)
    eq(fj(jdir / '2026-12-11-B7-lab-server' / 'journal.md'), None, "[plan] repo: the slot's own journal is allowed")
    check(fj(jdir / '2026-12-11-F9-other' / 'journal.md'), "another task's journal folder is refused")
    check(fj(plan / 'TODO.md'), 'the rest of the plan clone is refused')
    eq(fj(jdir / '2026-12-11-T3-x' / 'journal.md', task='B7,T3'), None, 'a task list takes each of its tasks')

    eq(tools.journal_tasks('B7', notes, '1'), 'B7,T3,F4', "a combined session's tasks come from its slot's brief")
    eq(tools.journal_tasks('X1', notes, '1'), 'X1', "a brief led by another task adds none")
    eq(tools.journal_tasks('B7', notes, ''), 'B7', 'no slot: the task alone')

    # through the hook itself, as the session calls it
    cfgf = root / 'runner.toml'
    cfgf.write_text(f'[plan]\njournal = "{jdir.as_posix()}"\n')
    env = {**os.environ, 'AGENT_RUNNER': '1', 'AGENT_RUNNER_WORKTREE': str(own), 'AGENT_RUNNER_SLOT': '1'}
    env.pop('AGENT_RUNNER_TASK', None)
    env.pop('AGENT_RUNNER_CONFIG', None)
    run = Path(__file__).resolve().parent.parent / 'run'

    def hook(p):
        ev = json.dumps({'tool_name': 'Write', 'tool_input': {'file_path': str(p)}, 'cwd': str(own)})
        out = subprocess.run([sys.executable, str(run), 'fence', str(root), str(runs), str(notes), '0'],
                             input=ev, capture_output=True, text=True, env=env, cwd=own)
        return out.stdout.strip()
    eq(hook(jdir / '2026-12-13-B7-a' / 'journal.md'), '', "the hook lets the slot's own journal through")
    eq(hook(jdir / '2026-12-13-T3-b' / 'journal.md'), '', "and a combined task's journal")
    check('deny' in hook(jdir / '2026-12-13-F9-c' / 'journal.md'), "but not another task's")
    check('deny' in hook(plan / 'TODO.md'), 'nor the plan itself')


if __name__ == '__main__':
    sys.exit(report([test_fence_journal]))
