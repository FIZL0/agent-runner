"""F768/C110: merge health, the looks: queue a look per finding, drop one whose finding cleared, the old ask."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable


def _plan_targets(home: Path | None = None) -> list[tuple[str, str]]:
    """Where the agent-runner plan is: [('', local root)] or [(ssh host, remote root)], local first."""
    import os
    from agent_runner import project_hosts as ph
    if home is None and os.environ.get('AGENT_RUNNER_NO_PLAN_TARGETS'):
        return []  # B1259: under the tests no plan command or ssh reaches a real project unless a home is given
    local = (home or Path.home()) / 'repos' / 'agent-runner'
    out = [('', str(local))] if (local / 'run').exists() else []
    for k, v in sorted(ph.load().items()):
        if k.lower() == 'agent-runner' and v.get('ssh') and str(v.get('path', '')).startswith('/'):
            out.append((v['ssh'], v['path']))
    return out


def queue_looks(found: list[dict], seen: list[str], log: Callable[[str], None] = print, run=None,
                home: Path | None = None) -> None:
    """C108a: queue the look of each finding whose key the last check saw too, unless an open look has the key."""
    import shlex
    import subprocess
    from agent_runner import hosts
    run = run or hosts.ssh_run
    todo = [f for f in found if f.get('key') in seen and f.get('look')]
    if not todo:
        return
    targets = _plan_targets(home)
    if not targets:
        log('merge health: no agent-runner project reachable; looks not queued')
        return

    def plan_text(t):
        try:
            if not t[0]:
                return (Path(t[1]) / 'plan' / 'TODO.md').read_text()
            return run(t[0], f'cat {shlex.quote(t[1] + "/plan/TODO.md")}')
        except Exception:  # noqa: BLE001
            return None
    texts = [plan_text(t) for t in targets]
    for f in todo:
        if any(x and re.search(rf'^- \[[ ~]\] .*\[{re.escape(f["key"])}\]', x, re.M) for x in texts):
            continue
        for t, x in zip(targets, texts):
            if x is None:
                continue
            try:
                if not t[0]:
                    r = subprocess.run([str(Path(t[1]) / 'run'), 'plan', 'add', *f['look'], '--force'], cwd=t[1],
                                       capture_output=True, text=True, timeout=120)
                    if r.returncode:
                        raise RuntimeError(r.stderr.strip()[:200] or f'exit {r.returncode}')
                else:
                    run(t[0], f'cd {shlex.quote(t[1])} && ./run plan add ' + ' '.join(shlex.quote(a) for a in f['look']) + ' --force')
                log(f'merge health: queued a look for {f["key"]}')
                break
            except Exception as e:  # noqa: BLE001
                log(f'merge health: look for {f["key"]}: {e}')
        else:
            log(f'merge health: no agent-runner plan reachable for {f["key"]}')


def _busy(t: tuple[str, str], tid: str, run) -> bool:
    """A slot works on the task or a merge lands it (plan.run_on); unknown counts as busy."""
    import shlex
    try:
        if not t[0]:
            import sys
            sys.path.insert(0, t[1]) if t[1] not in sys.path else None
            from agent_runner import plan
            from agent_runner.config import Config
            return bool(plan.run_on(Config(Path(t[1])), tid))
        code = ('from pathlib import Path; from agent_runner import plan; from agent_runner.config import Config; '
                f'print(plan.run_on(Config(Path("{t[1]}")), "{tid}") or "-")')
        return run(t[0], f'cd {shlex.quote(t[1])} && python3 -c {shlex.quote(code)}').strip() != '-'
    except Exception:  # noqa: BLE001
        return True


def drop_cleared(found: list[dict], logs: dict[str, str], log: Callable[[str], None] = print, run=None,
                 home: Path | None = None, busy=None) -> None:
    """C108b: plan drop an open look whose finding is gone, when its run's log was read in this check;
    a look a slot works on or merges stays."""
    import shlex
    import subprocess
    from agent_runner import hosts
    run = run or hosts.ssh_run
    busy = busy or (lambda t, tid: _busy(t, tid, run))
    live = {f.get('key') for f in found}
    for t in _plan_targets(home):
        try:
            if not t[0]:
                text = (Path(t[1]) / 'plan' / 'TODO.md').read_text()
            else:
                text = run(t[0], f'cat {shlex.quote(t[1] + "/plan/TODO.md")}')
        except Exception:  # noqa: BLE001
            continue
        for m in re.finditer(r'^- \[[ ~]\] \*\*([A-Z]+\d+[a-z0-9]*)\*\*.*?\[(mh:(.+):[a-z]+)\]', text or '', re.M):
            tid, key, name = m[1], m[2], m[3]
            if name not in logs or key in live or busy(t, tid):
                continue
            why = f'the finding cleared ({key})'
            try:
                if not t[0]:
                    r = subprocess.run([str(Path(t[1]) / 'run'), 'plan', 'drop', tid, why], cwd=t[1],
                                       capture_output=True, text=True, timeout=120)
                    if r.returncode:
                        raise RuntimeError(r.stderr.strip()[:200] or f'exit {r.returncode}')
                else:
                    run(t[0], f'cd {shlex.quote(t[1])} && ./run plan drop {tid} {shlex.quote(why)}')
                log(f'merge health: dropped {tid}, {why}')
            except Exception as e:  # noqa: BLE001
                log(f'merge health: drop {tid}: {e}')

def open_item(text: str | None = None) -> str:
    """The id of an old 'Merge health: answer which recommended change' item still open in the plan ('' when none)."""
    try:
        if text is None:
            from agent_runner.state import C
            text = Path(C.todo).read_text()
    except Exception:  # noqa: BLE001
        return ''
    m = re.search(r'^- \[[ ~]\] \*\*([A-Z]+\d+\w*)\*\*.*? Merge health: answer which recommended change', text, re.M)
    return m[1] if m else ''


def drop_old_item(log: Callable[[str], None] = print, root: Path | None = None) -> str:
    """C108c: an old open answer-which-change item (filed before the check stopped asking) is dropped from this
    project's own plan; returns the id dropped ('' when none or it failed)."""
    import subprocess
    try:
        if root is None:  # T187: the plan may live in its own repo (`[plan] repo`), and an installed run has no ./run
            from agent_runner.config import runner_cmd
            from agent_runner.state import C
            root, todo, cmd = Path(C.root), Path(C.todo), runner_cmd()
        else:
            todo, cmd = root / 'plan' / 'TODO.md', [str(root / 'run')]
        tid = open_item(todo.read_text())
        if not tid:
            return ''
        r = subprocess.run([*cmd, 'plan', 'drop', tid, 'merge health no longer asks'], cwd=root,
                           capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[:200] or f'exit {r.returncode}')
        log(f'merge health: dropped the old question {tid}')
        return tid
    except Exception as e:  # noqa: BLE001
        log(f'merge health: drop old question: {e}')
        return ''


AT = [0.0]
