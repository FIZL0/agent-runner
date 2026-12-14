"""F731d (concept K51, part 4): branch ownership and clean-up. Each branch of the branches list (F731a) gets its owner,
and on request the branches nobody needs any more are deleted: ones already merged into the main branch, and task
branches whose task is no longer open (done or dropped) that no session works in.

A branch checked out in a worktree is never a candidate: a session (or a person) owns it. wip/* (parked work) and
branches people keep are only offered when merged. `plan(rows, merged, open_ids)` is pure (tests feed it);
`main(argv)` is `python3 -m agent_runner.branch_cleanup [--yes] [--json]`: it lists by default, and deletes only with
--yes."""
from __future__ import annotations

import json
import sys

from agent_runner import branches


def reason(r: dict, merged: set[str], open_ids: set[str]) -> str:
    """Why branch row `r` can go ('merged', 'abandoned'), or '' to keep it."""
    if r['worktree']:
        return ''
    if r['branch'] in merged:
        return 'merged'
    if r['kind'] == 'task' and r['task'] and r['task'] not in open_ids:
        return 'abandoned'
    return ''


def plan(rows: list[dict], merged: set[str], open_ids: set[str]) -> list[dict]:
    """The rows that can be cleaned up, each with its owner and the reason."""
    out = []
    for r in rows:
        why = reason(r, merged, open_ids)
        if why:
            out.append({**r, 'reason': why})
    return out


def text(cands: list[dict], deleted: bool) -> str:
    if not cands:
        return 'No branches to clean up.'
    w = max(len(c['branch']) for c in cands)
    head = 'Deleted:' if deleted else 'Can be cleaned up (run again with --yes to delete):'
    return '\n'.join([head] + [f"  {c['branch']:<{w}}  {c['reason']:<9}  {c['owner']}" for c in cands])


def main(argv: list[str]) -> int:
    from agent_runner import state, plan as P
    from agent_runner.gitops import git
    from agent_runner.state import default_branch
    if any(a not in ('--json', '--yes') for a in argv):
        print('usage: branch_cleanup [--yes] [--json]', file=sys.stderr)
        return 2
    state.init()
    root, main_b = state.ROOT, default_branch()
    rs = branches.rows(*branches.read(root), main_b)
    merged = {l.strip(' *+') for l in git('branch', '--merged', main_b, '--format=%(refname:short)',
                                          cwd=root).stdout.splitlines()}
    cands = plan(rs, merged, P.open_ids(state.plan_text(main_b)))
    if '--yes' in argv:
        done = []
        for c in cands:
            flag = '-d' if c['reason'] == 'merged' else '-D'
            if git('branch', flag, c['branch'], cwd=root).returncode == 0:
                done.append(c)
        cands = done
    print(json.dumps(cands, indent=1) if '--json' in argv else text(cands, '--yes' in argv))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
