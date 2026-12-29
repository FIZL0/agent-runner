"""`done`'s refusals: why it will not take its arguments (`--until`, `--artifact`, a CONFIRM naming a missing concept)."""
from __future__ import annotations

import re
import sys

from agent_runner import plan_concepts
from agent_runner import asks, plan


def _prog() -> str:
    from agent_runner import done
    return done.PROG  # read late: a wrapper sets its own name


def until_refusal(a, c) -> str | None:
    """F427b: why `done` refuses its `--until`, or None."""
    if a.until is None:
        return None
    if not a.blocked:
        return f'{_prog()}: --until goes with --blocked WHY. Nothing ticked.'
    if a.after:
        return plan.UNTIL_AFTER.format(prog=_prog())
    try:
        plan.until_list(a.until, c)
    except SystemExit as e:
        return str(e).replace(plan.PROG, _prog(), 1)
    return None


def _tools_here() -> dict:
    """B1281: this project's [run.tools], {} when no config is loaded."""
    try:
        from agent_runner import state as S
        t = S.C.run.get('tools') or {}
    except Exception:  # noqa: BLE001 - no config: no tools to check against
        t = {}
    return t if isinstance(t, dict) else {}


def outcome_refusal(a, c=None) -> str | None:
    """F674: why `done` refuses its outcome flags (--result, --skipped-check/--by, --filed/--next, --reproduced)."""
    from agent_runner import outcome
    known = None
    if c is not None and getattr(a, 'filed', None):
        try:
            known = set(plan_concepts.titles(c.done, c.todo, width=200))
        except (OSError, SystemExit, AttributeError):
            known = None
    why = outcome.refusal(a.id, getattr(a, 'result', None), getattr(a, 'skipped_check', None) or [],
                          getattr(a, 'by', None) or [], getattr(a, 'filed', None), getattr(a, 'next', None),
                          getattr(a, 'reproduced', None), _prog(), known, bool(getattr(a, 'blocked', None)))
    if why or getattr(a, 'blocked', None):
        return why or outcome.blocked_tool_refusal(getattr(a, 'blocked', None), _tools_here(), _prog())  # B1281
    if why := _evidence_refusal(a, c):  # F784
        return why
    tools = {}
    try:  # F747: a by-hand check a configured shared tool can run is the agent's to run
        from agent_runner import state as S
        tools = S.C.run.get('tools') or {}
    except Exception:  # noqa: BLE001 - no config: no tools to check against
        tools = {}
    return outcome.tool_refusal(getattr(a, 'skipped_check', None) or [], getattr(a, 'by', None) or [], tools, _prog())


def _kept(tid: str) -> bool:
    """B1062: whether concept `tid`'s page has a kept copy (<notes>/concepts/<tid>.html); True when no run is known."""
    from agent_runner import state as S
    try:
        return S.C.notes('concepts', f'{tid}.html').is_file()
    except Exception:  # noqa: BLE001 - no config: nothing to check against
        return True


def artifact_refusal(a) -> str | None:
    """Why `done` refuses these arguments, or None: a concept task finishes only with the page it published."""
    if a.artifact and not re.match(r'https?://\S+$', a.artifact) and a.artifact != f'/concept/{a.id}':  # F406e: local page
        return f'{_prog()}: --artifact takes the page\'s URL (https://…), not {a.artifact!r}'
    if a.artifact == f'/concept/{a.id}' and not a.blocked and not _kept(a.id):  # B1062: a local page with no copy shows nothing
        return (f'{_prog()}: --artifact /concept/{a.id} needs the page kept: publish it with `{_prog()} publish-page '
                f'<the page>` first, or give its https URL. Nothing ticked.')
    if plan_concepts.concept(a.id) and not a.artifact and not a.blocked:
        return (f'{_prog()}: {a.id} is a concept task: it builds nothing, it publishes a page of options. Publish it '
                f'(the Artifact tool), then\n    {_prog()} {a.id} "<msg>" --artifact <its url>\nNothing ticked.')
    return None


def concept_link_refusal(tid: str, why: str | None, c) -> str | None:
    """B839: why `done --blocked` refuses a CONFIRM whose line or ask file names /concept/<ID> of a task that is no
    concept: no concept is filed for it, so that page is in no Concepts list and the person cannot open it."""
    if not re.match(r'\s*CONFIRM:', why or ''):
        return None
    text = why or ''
    try:
        f = asks.ask_file(tid, c)
        if f.is_file():
            text += '\n' + f.read_text(encoding='utf-8')
    except OSError:
        pass
    bad = sorted({i for i in re.findall(r'/concepts?/([A-Za-z]+\d+[a-z]*)', text) if not plan_concepts.concept(i)})
    if not bad:
        return None
    return (f'{_prog()}: the CONFIRM names /concept/{bad[0]}, but no concept is filed for {", ".join(bad)}: the person '
            f'has no such page to open. Put what they watch or look at in the ask file\'s "shots" (pictures, or .mp4 '
            f'and .webm videos under {asks.ask_file(tid, c).with_suffix("")}/, 50 MB each), or give a link they can '
            f'open. Nothing blocked.')


REVIEW_FORMS = 'nothing|skipped|fixed:<what>|filed:<IDs>|fixed:<what>;filed:<IDs>'


def review_line(value: str | None) -> str | None:
    """F675: the `review: …` line `done --review VALUE` writes at the end of the commit message, or None when
    VALUE is not one of REVIEW_FORMS."""
    v = (value or '').strip()
    if v == 'nothing':
        return 'review: nothing'
    if v == 'skipped':
        return 'review: skipped (small)'
    m = re.fullmatch(r'(?:fixed:\s*(?P<fx>[^;]*[^;\s])\s*)?(?:;?\s*filed:\s*(?P<fl>[A-Za-z]+\d+[a-z]*(?:\s*,\s*[A-Za-z]+\d+[a-z]*)*))?', v)
    if not v or not m or v.startswith(';') or not (m['fx'] or m['fl']) or (m['fx'] and m['fl'] and ';' not in v):
        return None
    parts = ([f'fixed {m["fx"]}'] if m['fx'] else []) + ([f'filed {m["fl"]}'] if m['fl'] else [])
    return 'review: ' + '; '.join(parts)


def review_needed(a) -> bool:
    """F675: a task that ticks owes its review outcome when the spec review is on, unless it is a concept."""
    from agent_runner import brief
    return not a.blocked and brief.review_on() and not plan_concepts.concept(a.id)


def review_refusal(a, needed: bool | None = None) -> str | None:
    """F675: why `done` refuses its `--review` (missing where the spec review is owed, or malformed), or None."""
    val = getattr(a, 'review', None)
    if val is None:
        if not (review_needed(a) if needed is None else needed):
            return None
        return (f'{_prog()}: say how the spec review ended: add --review {REVIEW_FORMS}, e.g.\n'
                f'    {_prog()} {a.id} "<msg>" --review nothing\nNothing ticked.')
    if review_line(val) is None:
        return (f'{_prog()}: --review {val!r} is not one of {REVIEW_FORMS}, e.g. --review "fixed:the empty case" '
                f'or --review filed:B12,F13. Nothing ticked.')
    return None


def _evidence_refusal(a, c=None) -> str | None:
    """F784: a bug task's --reproduced is backed by its journal, and an unreproduced one leaves a check by hand."""
    from agent_runner import bug_evidence
    journal = None
    try:
        if c is not None and c.journal:
            from agent_runner.done_writeup import journal_entry
            journal = journal_entry(c, a.id) or None  # no entry written (or not notes.md): nothing to read
    except Exception:  # noqa: BLE001 - no config: no journal to read
        journal = None
    return bug_evidence.refusal(a.id, getattr(a, 'reproduced', None), getattr(a, 'by', None) or [], journal, _prog(),
                                bool(getattr(a, 'blocked', None)))


def recheck_refusal(a, c) -> str | None:
    """B1190a: why `done` refuses its `--recheck`, or None."""
    if getattr(a, 'recheck', None) is None:
        return None
    if not a.blocked:
        return f'{_prog()}: --recheck goes with --blocked WHY. Nothing ticked.'
    from agent_runner import recheck
    why = recheck.refusal(a.blocked, recheck_list(a.recheck), c)
    return f'{_prog()}: {why}. Nothing ticked.' if why else None


def recheck_list(text: str) -> list[str]:
    """The checks of `--recheck a,b`."""
    return [x.strip() for x in (text or '').split(',') if x.strip()]


def parked_notice(why: str | None, after: str | None = None, until: str | None = None) -> str | None:
    """F837: what `done --blocked` tells an agent whose WHY asks the person nothing (no CONFIRM/DECIDE/BLOCKED label)
    and waits on no task or check: such a block is parked, off Needs you and with no push, so say so."""
    t = (why or '').strip()
    if not t or after or until or re.match(r'(?:CONFIRM|DECIDE|BLOCKED):', t) or re.match(r'\((?:after|until) ', t):
        return None
    return (f'{_prog()}: note: "{t[:80]}" asks the person nothing, so it is parked: off Needs you, no push. If a person '
            f'can unblock it, block again starting with CONFIRM:, DECIDE: or BLOCKED: and the one thing they do; '
            f'a wait on a task or an outside check takes --after ID or --until CHECK.')
