"""Research tasks at the merge (F36, B221, B225): which of a research task's files are code, and the card that holds it."""

from __future__ import annotations

import re

from agent_runner import audit_fix, plan as P, plan_concepts, research_queue
from agent_runner.brief import findings_globs, research_task
from agent_runner.done import docs_only
from agent_runner.state import C, EV_LEFT, git, log, note, plan_text
from agent_runner.strays import new_empty


def research_code(tid: str, branch: str) -> list[str]:
    """F36: the files task/<tid> changes beyond its findings (`brief.findings_globs`, the list its brief names)
    when `tid` is a research task; [] for any other task or a findings-only diff. Files that are new and empty
    (`new_empty`) count only beside real code (B224)."""
    if (own := audit_fix.beyond(tid, branch)) is not None or not research_task(tid):  # F418
        return own or []
    globs = findings_globs()
    files = git('diff', '--name-only', '--no-renames', '-z', f'{branch}...task/{tid}').stdout.split('\0')
    code = [f for f in files if f and not f.endswith('.md') and not docs_only([f], globs)]  # F755: Markdown is no code
    return code if set(code) - set(new_empty(tid, branch)) else []


def research_says(tid: str, branch: str, title: str) -> str:
    """B221: what task/<tid> changes, in plain words for the question: its release note's first line, else its done
    message, else the task's `title`; without what would end the question early (a link, a bracket, a ` — `)."""
    said = ''
    note_md = git('show', f'task/{tid}:release-notes/{tid}.md')
    if not note_md.returncode:
        said = next((l for l in note_md.stdout.splitlines() if l.strip() and not l.startswith(('#', '---'))), '')
    for s in git('log', '--no-merges', '--format=%s', f'{branch}..task/{tid}').stdout.splitlines():
        if said:
            break
        s = re.sub(rf'^{re.escape(tid)}\b[:\s]*', '', s)
        said = '' if re.match(r'\(?wip\b|.*\(wip\)$', s, re.I) else s
    said = re.sub(r'https?://\S+', '', said or title)
    said = ' '.join(re.sub(r'[\[\]`*]|\bBLOCKED:|\bDECIDE:| [—|] ', ' ', said).split()).lstrip('-— ').rstrip(' .:')
    said = said if len(said) <= 160 else said[:160].rsplit(' ', 1)[0].rstrip(' ,;:-') + '…'
    return said[:1].upper() + said[1:]


def research_asked(tid: str, branch: str, item: str) -> str:
    """B221: the person's own words that asked for `tid`'s code, as its commits quote them (`plan_concepts.asked_for`); ''."""
    try:
        long = P.long_form(C.plan_dir, tid).read_text(encoding='utf-8')
    except OSError:
        long = ''
    try:
        told = plan_concepts.told_file(C, tid).read_text(encoding='utf-8')
    except OSError:
        told = ''
    messages = git('log', '--format=%B', f'{branch}..task/{tid}').stdout
    return plan_concepts.asked_for(messages, plan_concepts.person_words(item, tid, long, told))


def plan_item(tid: str, branch: str) -> str:
    """`tid`'s item in the plan, with its continuation lines; '' when it has none."""
    ls = plan_text(branch)
    i = next((i for i, l in enumerate(ls) if (m := P.ITEM.match(l)) and m.group(3).rstrip('.') == tid), None)
    return '\n'.join(P._item_block(ls, i)) if i is not None else ''


def research_ok(tid: str, branch: str, item: str) -> str:
    """How the person let `tid`'s code land with its findings, for "as the person …": their answer ships it, or
    their own words asked for it; '' when they did not."""
    if plan_concepts.research_ships(item, tid):
        return 'answered'
    quote = research_asked(tid, branch, item)
    return f'asked for it: "{quote}"' if quote else ''


def research_unasked(tid: str, branch: str) -> bool:
    """B225: whether `research_held` would hold task/<tid>, without blocking it: such a task is never a rider in
    another task's merge, so its own turn asks the person."""
    return bool(research_code(tid, branch)) and not research_ok(tid, branch, plan_item(tid, branch))


def research_held(tid: str, branch: str) -> str | None:
    """F36: why task/<tid> does not merge: a research task whose diff touches code. It is blocked on a person
    (`DECIDE:`, B221) to ship the code or queue it as its own task; the branch is parked on wip/ by the caller.
    None when it may merge: no research task, findings only, the person's own words asked for the code
    (`research_asked`), or their answer ships it (`plan_concepts.research_ships`)."""
    if not (code := research_code(tid, branch)):
        return None
    item = plan_item(tid, branch)
    shown = ', '.join(code[:8]) + (f' and {len(code) - 8} more' if len(code) > 8 else '')
    if ok := research_ok(tid, branch, item):
        log(f'{tid}: research that changes code ({shown}); merged, as the person {ok}')
        return None
    if not research_queue.asks() and research_queue.landing(tid, branch, code, item, shown):  # F744: no card
        return None
    why = f'research changes no product, and this diff changes code: {shown}'
    ask = (f'DECIDE: {research_says(tid, branch, plan_concepts.title_of(item) if item else tid)}. This is finished, but held '
           f'because {tid} was research, which changes no product. "{plan_concepts.SHIP}" merges it with the findings. '
           f'"{plan_concepts.QUEUE}" keeps only the findings now and queues the rest. Ship these changes? {plan_concepts.RESEARCH_BUTTONS}'
           f' — it changes {shown}; the work is kept on wip/{tid}')
    if research_queue.block(tid, branch, ask):
        note(f'{tid}: LEFT FOR A HUMAN — {why}')
        log(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person', EV_LEFT, tid, why=why)
        return f'{why}; blocked on a person to ship it or queue it as its own task'
    return f'{why}; it could not be blocked now (TODO.md busy), so it starts again'

