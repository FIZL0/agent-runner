"""F731c (concept K51, part 3): the 'main has moved' notice of a long-lived branch. When the main branch has commits
the branch does not have, its tab shows a quiet notice with three ways to bring them in: one commit, a pick of
commits, or all of them. Each way is filed as a task like any other (so it is tested by the gate) that targets
the branch; nothing is brought in by itself (branch_queue.syncs_with_main is False).

The notice is shown only on the branch's tab: no push, no overview line, not in Needs you (`shown_on`).
Pure helpers take commit lists; `behind(root, name, main)` and `notice_for(root, name, main)` read git."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from agent_runner import branch_queue

# The only place the notice is drawn; everything else (push, overview, Needs you) stays silent.
PLACES = {'branch_tab': True, 'push': False, 'overview': False, 'needs_you': False}
WAYS = ('one', 'pick', 'all')


def shown_on(place: str) -> bool:
    """Whether the notice appears at `place` ('branch_tab', 'push', 'overview', 'needs_you')."""
    return PLACES.get(place, False)


@dataclass
class Notice:
    branch: str
    main: str
    commits: list[tuple[str, str]] = field(default_factory=list)  # (sha, subject), oldest first

    @property
    def moved(self) -> bool:
        return bool(self.commits)

    def text(self) -> str:
        n = len(self.commits)
        if not n:
            return ''
        return f'{self.main} has moved: {n} commit{"s" if n != 1 else ""} not on this branch yet.'


def bring_in_task(name: str, way: str, shas: list[str], main: str = 'main') -> str:
    """The task text that brings main's commits into branch `name`: 'one' (a single commit), 'pick' (the chosen
    commits, cherry-picked in order) or 'all' (merge main). It targets the branch and names the gate as its test."""
    branch_queue.branch_ref(name)  # checks the name
    if way not in WAYS:
        raise ValueError(f'not a way to bring in: {way!r}')
    if way == 'one' and len(shas) != 1:
        raise ValueError('bring in one takes exactly one commit')
    if way == 'pick' and not shas:
        raise ValueError('bring in a pick takes at least one commit')
    short = [s[:10] for s in shas]
    if way == 'all':
        what = f'Bring all of {main} into branch {name} (merge {main}), then run the gate'
    elif way == 'one':
        what = f'Bring commit {short[0]} from {main} into branch {name} (cherry-pick), then run the gate'
    else:
        what = f'Bring commits {", ".join(short)} from {main} into branch {name} (cherry-pick in this order), then run the gate'
    return f'{what} | branch: lane/{name}'


def behind(root: Path, name: str, main: str) -> list[tuple[str, str]]:
    """Main's commits the branch lacks, oldest first, as (sha, subject)."""
    from agent_runner.gitops import git
    r = git('log', '--reverse', '--format=%H%x09%s', f'{branch_queue.branch_ref(name)}..{main}', cwd=root)
    if r.returncode:
        return []
    return [tuple(l.split('\t', 1)) if '\t' in l else (l, '') for l in r.stdout.splitlines() if l]


def notice_for(root: Path, name: str, main: str) -> Notice:
    return Notice(name, main, behind(root, name, main))


BUTTONS = (('one', 'Bring in one'), ('pick', 'Pick commits'), ('all', 'Bring in all'))


def html(n: Notice) -> str:
    """The notice as drawn on the branch's tab: one quiet line, the newest commits, and the three bring-in buttons
    (only 'Bring in all' stands out). Empty when main has not moved."""
    from html import escape
    if not n.moved:
        return ''
    rows = ''.join(f'<li><code>{escape(s[:7])}</code> {escape(t)}</li>' for s, t in n.commits[-3:][::-1])
    more = len(n.commits) - 3
    if more > 0:
        rows += f'<li class="muted">and {more} more</li>'
    btns = ''.join(f'<button class="btn{" acc" if w == "all" else ""}" data-way="{w}"'
                   f' data-branch="{escape(n.branch)}">{label}</button>' for w, label in BUTTONS)
    return (f'<div class="card branch-notice" role="status" style="align-content:start"><p style="margin:0">{escape(n.text())}</p>'
            f'<ul class="branch-commits" style="margin:0;padding-left:18px;overflow-wrap:anywhere">{rows}</ul><div class="row" style="display:flex;flex-wrap:wrap;gap:8px">{btns}</div></div>')
