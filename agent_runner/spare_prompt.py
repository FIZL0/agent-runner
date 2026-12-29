"""F823b: what a (spare) task does. Its brief (as audit.prompt is an audit's) and `done`'s refusal of a diff with product
code in it. A (spare) task, queued by spare.py near the weekly reset, first settles old Needs you items from the code and
journal, else researches one new idea; it lands one findings page ending in one DECIDE, and builds nothing."""
from __future__ import annotations

import json

from agent_runner import plan as P, state as S
from agent_runner.spare import tagged

OLD_DAYS = 7  # a Needs you item older than this is one a (spare) task may settle
FOLDER = 'docs/spare'
# what a (spare) task may change: its findings, its journal, the plan and the changelog line `done` writes
KEEP = (f'{FOLDER}/', 'journal/', 'CHANGELOG.md')

PROMPT = """\
{tid} is a (spare) task: Claude usage left before the weekly reset would expire unused, so it is spent on one \
proposal for a person's yes or no. Use your normal model and effort for this kind of task; never max effort, and no \
parallel subagents: the usage is shared by every project on this login.

First choice of work: old Needs you items, waiting more than {days} days (`{runner} status`, the asks under \
.runner/asks/ and the sheets under .runner/sheets/). Pick ones you can settle, merge or shorten from the code, the \
journal and the plan alone: one that is already fixed on the main branch, two that ask the same thing, one whose \
question can be put shorter. Never answer for the person: what is the person's own choice stays theirs; you only \
propose. Only when no such item is there, take one new idea: web research on an open problem of this project, a \
likely bug, or a security or speed risk. Before you settle on it, check it against the plan (`{runner} plan`), \
DONE.md and the dropped tasks, so nothing already planned, done or refused comes back.

Result: one findings file, written to `{folder}/{tid}.md`, that ends in one DECIDE with your recommendation. Never \
publish it with `{runner} publish-page`: that makes a concept card with an embed. In the ask file, "summary" is one \
plain sentence of what is proposed; `done --blocked` puts the findings file's markdown (headings and lists) in the \
ask file's "text" itself, which Needs you shows rendered on a plain decision card. The build tasks it proposes are stored as that DECIDE's options (in the ask \
file's "options"), not filed and not started: none starts before the person says yes. Block with `{runner} done \
{tid} "<msg>" --blocked "DECIDE: <the question> [<options>]"`.

Never ask about an item already under Needs you (an ask, a sheet, a blocked task, a wait on a version \
or a task): it has its own question there. When your research finds one settled, note that on the item's own task \
with `{runner} plan note <ID> "<what settles it>"` and end with no question about it.

No product code changes: change only `{folder}/`, your journal and the changelog line; `done` refuses a diff with \
anything else. Never publish the findings outside this repo, open issues or pull requests, or post them anywhere: \
many repos are public, and a security finding above all stays here.
"""


def is_spare(tid: str, ls: list[str] | None = None) -> bool:
    """Is `tid` a (spare) task, by the plan's lines `ls` (else the plan file's)."""
    try:
        ls = P.lines(S.C.todo) if ls is None else ls
    except (OSError, AttributeError):
        return False
    return any(t.rstrip('.') == tid and tagged(ls[i]) for _, _, t, _, i in P.iter_tasks(ls))


DEEP = """\
{tid} is a (spare) task: Claude usage left before the weekly reset would expire unused, so it is spent on one deep \
audit of the project. Use your normal model and effort for this kind of task; never max effort, and no parallel \
subagents: the usage is shared by every project on this login.

Pick one area of the project that no open task covers (`{runner} plan`): the least recently changed one (`git log`), \
or the one with the most bugs in DONE.md. Check it against the plan, DONE.md and the dropped tasks, so nothing \
already planned, done or refused comes back. Audit it end to end: read its code, run its tests, try it as a person \
would.

Result: a findings file, written to `{folder}/{tid}.md`, and 3 to 8 concrete follow-up tasks filed with \
`{runner} plan add <KIND> "<text>" --files <the files it changes> --pri normal`, each with a Check this machine can \
run; the run then builds them. Then finish with `{runner} done {tid} "<msg>"`. Anything that needs a person's pick \
is not filed: it ends on the findings file with one DECIDE instead (the build tasks as that DECIDE's options in the \
ask file's "options"), blocked with `{runner} done {tid} "<msg>" --blocked "DECIDE: <the question> [<options>]"`. \
Never publish the findings with `{runner} publish-page`.

Never ask about an item already under Needs you (an ask, a sheet, a blocked task, a wait on a version \
or a task): it has its own question there. When your research finds one settled, note that on the item's own task \
with `{runner} plan note <ID> "<what settles it>"` and end with no question about it.

No product code changes: change only `{folder}/`, your journal and the changelog line; `done` refuses a diff with \
anything else. Never publish the findings outside this repo, open issues or pull requests, or post them anywhere: \
many repos are public, and a security finding above all stays here.
"""


def brief_kind() -> str:
    """F857: [run] spare_brief, 'proposal' (also when unset or unknown) or 'deep'."""
    try:
        v = (getattr(S.C, 'run', None) or {}).get('spare_brief', 'proposal')
    except AttributeError:
        v = 'proposal'
    return 'deep' if v == 'deep' else 'proposal'


def prompt(tid: str, runner: str = '', kind: str | None = None) -> str:
    """The (spare) paragraphs of `tid`'s brief: the proposal one, or the deep audit one by [run] spare_brief."""
    text = DEEP if (kind or brief_kind()) == 'deep' else PROMPT
    return text.format(tid=tid, runner=runner or S.C.command, days=OLD_DAYS, folder=FOLDER)


def card_text(tid: str, cwd, ask, ls: list[str] | None = None) -> bool:
    """B1222: put (spare) task `tid`'s findings file (`FOLDER`/<tid>.md under `cwd`) in its ask file `ask` as "text",
    the markdown the Needs you card renders with its headings and lists (an ask's "summary" is one line, its
    whitespace folded). A "text" the agent wrote stays. True when it wrote it."""
    from pathlib import Path
    if not is_spare(tid, ls):
        return False
    try:
        md = (Path(cwd) / FOLDER / f'{tid}.md').read_text(encoding='utf-8').strip()
        if not md:
            return False
        ask = Path(ask)
        d = json.loads(ask.read_text(encoding='utf-8')) if ask.is_file() else {}
        if not isinstance(d, dict) or (isinstance(d.get('text'), str) and d['text'].strip()):
            return False
        d['text'] = md
        ask.parent.mkdir(parents=True, exist_ok=True)
        ask.write_text(json.dumps(d, indent=1), encoding='utf-8')
        return True
    except (OSError, ValueError):
        return False


def product_files(names: list[str], plan_dir: str = '') -> list[str]:
    """The changed paths in `names` a (spare) task may not change."""
    keep = KEEP + ((plan_dir.rstrip('/') + '/',) if plan_dir not in ('', '.') else ('TODO.md', 'DONE.md'))
    return [n for n in names if n and not n.startswith(keep) and n not in keep]


def refusal(tid: str, names: list[str], plan_dir: str = '', prog: str = 'done', ls: list[str] | None = None) -> str | None:
    """Why `done` refuses the (spare) task `tid` whose diff changes `names`, or None."""
    if not is_spare(tid, ls):
        return None
    bad = product_files(names, plan_dir)
    if not bad:
        return None
    return (f'{prog}: {tid} is a (spare) task and changes no product code, but its diff changes '
            f'{", ".join(bad[:8])}{" …" if len(bad) > 8 else ""}. Take those changes out (propose them as the '
            f'DECIDE\'s options instead). Nothing ticked.')
