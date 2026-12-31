"""`./run done <ID> "<message>"`: how a session finishes a task, in one call that cannot be half-done.

    ./run done T4 "T4: the parser reads nested lists"
    ./run done T4 "T4 (part): lists parse, maps do not" --blocked "maps need T7's tokenizer" --after T7

In order: the test gate (`[run] test`), then tick the task (or
block it), `git add -A`, commit, and push the branch it committed on — unless that is the shared branch,
which only the runner pushes, after a merge.

One command rather than five because each of the five is a step a session forgets: a tick without the
commit, a commit without the tests, a branch never pushed. A failing gate commits nothing and ticks
nothing, so a "done" task is always one whose tests passed. Failed gates are counted per task in the
worktree's git dir (a pass or a block resets it): after three, `done` runs one more only if the worktree's content
changed since the last failure, and refuses `--blocked "CONFIRM: …"` until then (any other why blocks). If that one
fails too, it refuses until the task is blocked.

`[run] done_test` (F178) is what `done` runs in place of the test gate, on a docs-only diff too; the merge still
runs the gate, so a pass of it alone never lets a merge skip it.

`[run] affected_tests` (F549) is what `done` runs in place of the test gate, given the files the work changed
(`{files}` in it, else appended; also `$AGENT_RUNNER_CHANGED`); like done_test, the merge still runs the whole gate.

A diff that is docs only (every file the worktree changes since the shared branch matches `[run] docs_files`)
skips the gate: `done` says 'docs only, gate skipped' and runs `[run] docs_check` instead, if one is set.

`--blocked WHY` marks it `[~]` instead. Say what would unblock it. If what it waits on is another task
landing, `--after ID[,ID]` (or just naming the open ids in WHY) lets a run reopen it once they merge. A CONFIRM or
BLOCKED that waits for an open task or release with no `--after`, or over 200 characters with no ask file, is refused.

`--until CHECK[,CHECK]`, with `--blocked`, is for a wait this machine can check by itself (`version:X.Y.Z` agent-runner's version, `release:X.Y.Z` this project's own release,
`login:PROVIDER`, `tool:NAME`, `check:NAME`, `date:YYYY-MM-DD`; all must pass), in place of `--after`. A bad check is refused before the
gate runs.

F416: before the gate, a diff that deletes or renames a file, test, setting or command is checked for what still names
it: a dead path in code, config or CI is refused, and the rest is a list to answer once, with `--named "1 filed B12; 2
kept because …"` (`stale.py`).

`--artifact URL` is the page a concept task (kind K) published: required for one, which builds nothing.
It notes the link on the task (and in its journal), and files the build task blocked until a person
approves an option (`plan approve`). F74: it also keeps a local copy of the page at <notes>/concepts/<ID>.html
for the run page to show inline: `--page FILE` (the HTML it was published from), else the newest .html file
the worktree changed.

F445b: `--ready WHAT [--ready-link URL]` (not with `--blocked`) is for a deliverable a person looks at or uses outside
the code: the task ticks as any other, and once it lands Needs you lists WHAT until they answer (`ready.py`).

    ./run done K7 "K7: three layouts for the settings page" --artifact https://claude.ai/code/artifact/…
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import sys
import tempfile
import time
from functools import partial
from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import asks, audit_fix, lessons_ask, plan, plansync, shared_tools, stale
from agent_runner.config import cfg, finished_mark
from agent_runner.done_docs import DOCS_SKIP, changed, docs_only  # noqa: F401  (moved; kept importable here)
from agent_runner.done_refusals import artifact_refusal, concept_link_refusal, outcome_refusal, until_refusal  # noqa: F401
from agent_runner.done_refusals import parked_notice  # F837
from agent_runner.done_refusals import recheck_list, recheck_refusal  # B1190a
from agent_runner.done_refusals import review_line, review_refusal
from agent_runner.done_writeup import (journal_entry, journal_link, keep_page, keep_writeup,  # noqa: F401
                                       logged_writeup, writeup, writeup_file)
from agent_runner.gitops import git, missing_remote, push, shared_branch, shared_name, shell


PROG = 'run done'  # the name in messages; a wrapper sets its own ('kit done')
TESTED = 'refs/agent-runner/tested/'  # + <ID>: the commit whose tree `done`'s gate passed on
PARTIAL = 'refs/agent-runner/done-test/'  # + <ID>: the tested commit, when only `[run] done_test` passed on it
MAX_FAILS = 3  # failed gates a task gets in one worktree; a fourth runs only on changed content (B186)
__all__ = ['gate', 'main', 'PROG']


def gate(cwd: Path, key: str = 'test', full: bool = False, env: dict | None = None,
         cmd: str | None = None) -> tuple[int, str]:
    """Run `[run] <key>` (or `cmd`) in `cwd`; (exit code, last lines of its output, or all of it). (0, '') when not set."""
    cmd = cmd if cmd is not None else cfg(cwd).run[key]
    if not cmd:
        return 0, ''
    from agent_runner import machine_budget as MB  # F859: wait (10 min at most) while the machine is under pressure
    limit, until = float(cfg(cwd).run.get('pressure_limit', MB.DEFAULT_LIMIT) or 0), time.time() + 600
    said = False
    while time.time() < until and (why := MB.pressed(limit)) and sum(MB.live_counts().values()) > 1:
        said or print(f'machine busy: {why}: the gate waits for it to ease (10 min at most)', flush=True)
        said = True
        time.sleep(15)
    env = {**os.environ, **(env or {})}
    env.update(MB.jobs_env(str(cwd), 1, env, Path(cwd)))
    rc, out = shell(cmd, cwd, env, cfg(cwd).run['command_timeout'])
    if rc is None:
        return 124, f'`{cmd}` ran past [run] command_timeout ({cfg(cwd).run["command_timeout"]}s): counted as failing'
    out = out.strip()
    return rc, out if full else '\n'.join(out.splitlines()[-15:])


def affected_cmd(template: str, files: list[str]) -> str:
    """F549: `[run] affected_tests` with the changed files: in place of `{files}`, else appended (shell-quoted)."""
    import shlex
    quoted = ' '.join(shlex.quote(f) for f in files)
    return template.replace('{files}', quoted) if '{files}' in template else f'{template} {quoted}'.rstrip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=PROG, description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('id', metavar='ID')
    ap.add_argument('message', metavar='MSG', help='the commit message')
    ap.add_argument('--blocked', metavar='WHY', help='mark it [~] instead of done: why, and what unblocks it')
    ap.add_argument('--device', metavar='WHERE', default=None,
                    help="F724: with --blocked: the device or place, written as the ask file's where")
    ap.add_argument('--step', metavar='STEP', action='append', default=[],
                    help="F724: with --blocked, repeatable: one step for the person, written as the ask file's steps")
    ap.add_argument('--recheck', metavar='CHECKS', default=None,
                    help='B1190a: with a BLOCKED: or CONFIRM: --blocked, checks (as --until takes) the runner repeats '
                         'by itself; the task reopens once all pass, the ask stays under Needs you meanwhile')
    ap.add_argument('--same-as', metavar='ID', default='',
                    help='B1145: with --blocked: this task waits on what task ID asks under Needs you; it joins that item')
    ap.add_argument('--after', metavar='IDS', default=None,
                    help='with --blocked: the tasks it waits on, comma-separated (default: read off WHY)')
    ap.add_argument('--until', metavar='CHECKS', default=None,
                    help='with --blocked: what it waits on that this machine checks by itself, comma-separated '
                         '(version:X.Y.Z of agent-runner, release:X.Y.Z of this project, login:PROVIDER, tool:NAME, check:NAME, date:YYYY-MM-DD); all must pass')
    ap.add_argument('--artifact', metavar='URL',
                    help="the page a concept task (K) published; required for one: its build waits for a person's OK")
    ap.add_argument('--page', metavar='FILE',
                    help='with --artifact: the local HTML file the page was published from; a copy is kept '
                         '(<notes>/concepts/<ID>.html) for the run page to show inline')
    ap.add_argument('--no-test', action='store_true', help='skip the gate (say why in the message)')
    ap.add_argument('--ready', metavar='WHAT',
                    help='F445b: what the task made for a person to look at or use outside the code, as Needs you '
                         'says it once the task lands ("Showcase video is ready: watch it")')
    ap.add_argument('--ready-link', metavar='URL', default='', help='with --ready: where it is')
    ap.add_argument('--result', metavar='RESULT', default=None, help='F674: fixed|partial|not-possible')
    ap.add_argument('--skipped-check', metavar='CHECK', action='append', default=[],
                    help='F674: a check you could not run; each with its own --by (repeatable)')
    ap.add_argument('--by', metavar='WHO', action='append', default=[],
                    help='F674: who can run the --skipped-check before it: person|device|runner')
    ap.add_argument('--leftover', metavar='STATE', default=None,
                    help='F570: state left behind, e.g. "phone keeps the experiment build"')
    ap.add_argument('--filed', metavar='IDS', default=None, help='F674: follow-up tasks you filed, comma-separated')
    ap.add_argument('--next', metavar='IDEA', default=None, help='F674: the next idea to try')
    ap.add_argument('--did', metavar='LINE', default=None, help='F674: one line of what was done')
    ap.add_argument('--reproduced', metavar='YES|NO|OBVIOUS', default=None, help='F674/F776: a bug (B) task, required: was the bug shown failing before the fix (obvious: a plain code fix)')
    ap.add_argument('--own-words', action='store_true',
                    help='B1297a: with --blocked DECIDE: the answer is the person\'s own words, no answer options')
    ap.add_argument('--named', metavar='ANSWERS',
                    help='answers the removal check\'s list of what still names what this diff removes, e.g. '
                         '"1 filed B12; 2-3 kept because <why>"')
    ap.add_argument('--changelog', metavar='LINE', default=None,
                    help='F683: the CHANGELOG.md line ("Added/Changed/Fixed: ..."); done writes it under Unreleased')
    ap.add_argument('--review', metavar='OUTCOME', default=None,
                    help='F675: how the spec review ended: nothing|skipped|fixed:<what>|filed:<IDs>')
    ap.add_argument('--outside-repo', metavar='WHAT', default=None,
                    help='F782: what the task edited outside the repo; refused while [plan] setup_doc is unchanged')
    a = ap.parse_args(argv)
    c = cfg()
    cwd = c.root
    if where := held_elsewhere(a.id, cwd):  # B1339: never tick and commit in a checkout that lacks the task's work
        print(f'{PROG}: task/{a.id} is checked out in {where}, not here ({cwd}): run `{PROG} {a.id} ...` there, '
              f'so its commit holds the work. Nothing ticked, nothing committed.', file=sys.stderr)
        return 2
    if os.environ.get('AGENT_RUNNER_SLOT'):  # B1309: `finish` waits while this runs
        from agent_runner.tools import mark_done_running
        mark_done_running()
    from agent_runner import outside_repo
    if not a.blocked and a.outside_repo is not None:  # F782
        if why := outside_repo.refusal(a.outside_repo, cwd, outside_repo.setup_doc(c), c.master_branch or 'main', PROG):
            print(why, file=sys.stderr)
            return 2
    elif not a.blocked:  # F782: the question, asked on every finish
        print(f'{PROG}: edited anything outside the repo? Then record it in {outside_repo.setup_doc(c)} '
              f'and pass --outside-repo "<what>".', file=sys.stderr)
    if why := outcome_refusal(a, c):  # F674
        print(why, file=sys.stderr)
        return 2
    if why := review_refusal(a):  # F675
        print(why, file=sys.stderr)
        return 2
    if why := skipped_check_refusal(getattr(a, 'skipped_check', None) or [], PROG):  # F467a
        print(why, file=sys.stderr)
        return 2
    from agent_runner import prompts
    if why := prompts.confirm_refusal(getattr(a, 'blocked', None) or '', PROG):  # F855
        print(why, file=sys.stderr)
        return 2
    if a.review:  # F675: the line PR mode and History read, written by done
        a.message = re.sub(r'(?m)^review:.*\n?', '', a.message).rstrip() + '\n\n' + review_line(a.review)
    from agent_runner import device_wait
    if dev := device_wait.fill_until(a, c):  # B1146: a device wait reopens by itself, not under Needs you
        print(f'{PROG}: waits for {dev}: reopens by itself once its check sees it (--until tool:{dev})')
    if why := until_refusal(a, c):  # F427b
        print(why, file=sys.stderr)
        return 2
    if why := recheck_refusal(a, c):  # B1190a
        print(why, file=sys.stderr)
        return 2
    if a.ready and (a.blocked or a.artifact or plan_concepts.concept(a.id)):  # F445b: never twice with a concept or an ask
        print(f'{PROG}: --ready goes with a task that ticks, not with --blocked or a concept page, which ask the '
              f'person already. Nothing ticked.', file=sys.stderr)
        return 2
    if (a.device or a.step) and not a.blocked:
        print(f'{PROG}: --device and --step go with --blocked', file=sys.stderr)
        return 2
    if a.blocked:
        if a.same_as:  # B1145: join the Needs you item that task asks, word for word
            from agent_runner.plan_wait import same_as_why
            a.blocked = same_as_why(a.same_as, a.blocked)
        from agent_runner.ask_rules import yes_no_decide
        a.own_words = a.own_words or not re.match(r'\s*DECIDE:', a.blocked)  # B1297a: a B1282 Yes/No passes
        if (q := yes_no_decide(a.blocked)) != a.blocked:  # B1282: a question gets Yes/No buttons
            print(f'{PROG}: the block asks a yes/no question, filed as a DECIDE: {q}', file=sys.stderr)
            a.blocked = q
        asks.write_flags(a.id, a.device, a.step, c)  # F724: before the line's check, which reads the ask file
        if a.recheck is not None:  # B1190a
            from agent_runner import recheck
            recheck.keep(a.id, recheck_list(a.recheck), c)
    if why := asks.line_refusal(a.id, a.blocked, a.after, a.until, c, PROG):  # B795
        print(why, file=sys.stderr)
        return 2
    if a.blocked:  # F840a: the question rules
        from agent_runner import ask_rules
        from agent_runner.brief import has_sheet
        if why := asks.options_refusal(a.blocked, asks.ask_file(a.id, c), PROG, a.own_words,
                                       has_sheet=has_sheet(a.id)):  # B1297a
            print(why, file=sys.stderr)
            return 2
        if why := ask_rules.refusal(PROG, ask_rules.line_problems(a.blocked, asks.ask_file(a.id, c), has_sheet(a.id))):
            print(why, file=sys.stderr)
            return 2
    if a.blocked and (n := parked_notice(a.blocked, a.after, a.until)):  # F837
        print(n, file=sys.stderr)
    if why := concept_link_refusal(a.id, a.blocked, c):  # B839
        print(why, file=sys.stderr)
        return 2
    if not a.blocked and tested_tick(a.id, c) and not git('status', '--porcelain', cwd=cwd).stdout.strip():
        print(f'{a.id} is already ticked and committed, and its gate passed on this commit: nothing to do again')
        push_task(c)  # a `done` cut off before its push
        return finished(c, a)  # B172: the mark may be gone
    if not a.artifact and not a.blocked and plan_concepts.concept(a.id):  # F106f: the page `run publish-page` published
        from agent_runner.page_copy import concept_url
        a.artifact = concept_url(a.id, c) or None
        if a.artifact:
            a.page = a.page or (str(p) if (p := c.notes('concepts', f'{a.id}.html')).is_file() else None)
    if why := artifact_refusal(a):
        print(why, file=sys.stderr)
        return 2
    from agent_runner import page_asked
    if why := page_asked.refusal(a, c, prog=PROG):  # B1194: a page asked for and none filed
        print(why, file=sys.stderr)
        return 2

    if os.environ.get('AGENT_RUNNER_SLOT') and not a.blocked:  # F98: the page the person approves the push on
        from agent_runner import pitch
        if pitch.on(c) and (why := pitch.part_problem(a.id, c)):
            print(f'{PROG}: {why} before {a.id} is done: what a person reads before they approve the push (your brief '
                  f'says how). Nothing ticked.', file=sys.stderr)
            return 2
    if c.pr and not a.blocked:  # F419: what its pull request says
        from agent_runner import pr
        if why := pr.done_problem(a.id, a.message, c):
            print(f'{PROG}: {why} (your brief says how). {a.id} is not done. Nothing ticked.', file=sys.stderr)
            return 2
    if why := gate_limit(a, cwd):
        print(why, file=sys.stderr)
        return 1
    if not a.blocked and (why := stale.refusal(a.id, a.named, c, content_hash(cwd), PROG)):  # F416
        print(why, file=sys.stderr)
        return 2
    if why := audit_fix.refusal(a.id, a.blocked, c, lambda: content_hash(cwd), PROG):  # F418
        print(why, file=sys.stderr)
        return 2
    if why := spare_refusal(a.id, c, cwd):  # F823b
        print(why, file=sys.stderr)
        return 2
    if a.blocked:  # B1222: a (spare) proposal's findings, rendered on its Needs you card
        from agent_runner import spare_prompt
        try:
            spare_prompt.card_text(a.id, cwd, c.notes('asks', f'{a.id}.json'), plan.lines(c.todo))
        except OSError:
            pass
    if a.changelog and not a.blocked:  # F683: after the refusals, before the gate hashes what it tests
        print('CHANGELOG.md: ' + {True: 'line written under Unreleased', False: 'line already there',
                                  None: 'none in this project, line not written'}[changelog_line(cwd, a.changelog, a.id)])
    a.docs = docs = bool(not a.no_test and c.run['test'] and docs_only(changed(cwd), c.run['docs_files']))
    own = c.run['done_test']  # F178: in place of `test`, whatever the diff is
    affected = '' if own else c.run.get('affected_tests', '')  # F549
    if docs and not own:  # no tested ref either: the merge decides by its own diff
        print(DOCS_SKIP + (f' (docs check: {c.run["docs_check"]})' if c.run['docs_check'] else ''))
    capped = bool(a.blocked) and last_fail(fails_file(cwd, a.id))[0] >= MAX_FAILS  # B879
    if not a.no_test:
        from agent_runner import merge_rows  # B852: the run page says Waiting to test, then Testing
        if own or not docs:
            merge_rows.mark_slot_gate(c, a.id, cwd, 'waiting')
            shared_tools.gate_wait(c)  # B184
        merge_rows.mark_slot_gate(c, a.id, cwd, 'testing')
        try:
            content = '' if a.blocked else content_hash(cwd)  # before the gate: what it ran on, not what it wrote
            key = 'done_test' if own else 'docs_check' if docs else 'affected_tests' if affected else 'test'
            if key == 'affected_tests':  # F549: only the tests the changed files touch; the merge runs them all
                files = changed(cwd)
                rc, tail = (gate(cwd, key, env={**os.environ, 'AGENT_RUNNER_CHANGED': '\n'.join(files)},
                                 cmd=affected_cmd(affected, files)) if files else (0, ''))  # none: nothing to test
            else:
                rc, tail = gate(cwd, key)
            if own and docs and not rc and c.run['docs_check']:
                key = 'docs_check'
                rc, tail = gate(cwd, key)
        finally:
            merge_rows.clear_slot_gate(c, a.id)
        if rc:
            print(tail)
            lessons_ask.mark_failed_gate(cwd, a.id)  # F414
            n = 0
            if a.blocked:
                last = 'Commit only what is solid, and'
            elif cut_off(rc):  # B879: a killed or timed-out gate says nothing about the code
                n = last_fail(fails_file(cwd, a.id))[0]
                last = f'The gate was cut off (exit {rc}): not counted as a failed gate. Run it again, or'
            elif (n := fails(cwd, a.id, add=True, content=content)) > MAX_FAILS:
                last = (f'That is {n} failed gates on {a.id}: {PROG} refuses any more until it is blocked. Commit what '
                        f'is solid and')
            elif n == MAX_FAILS:
                last = (f'That is {n} failed gates on {a.id}: {PROG} refuses a fourth unless you change something. Fix '
                        f'it and run {PROG} again (one last gate), or commit what is solid and')
            else:
                last = f'Failed gate {n} of {MAX_FAILS}. Fix it, or commit what is solid and'
            block_why = '<why + what unblocks it>' if a.blocked or n < MAX_FAILS else BLOCK_WHY
            what = {'docs_check': f'The docs check (`{c.run["docs_check"]}`)',
                    'done_test': f'[run] done_test (`{own}`)',
                    'affected_tests': f'[run] affected_tests (`{affected}`)'}.get(key, 'The test gate')
            print(f'\n{what} failed: nothing ticked, nothing committed. {last}\n'
                  f'    {PROG} {a.id} "<msg>" --blocked "{block_why}"', file=sys.stderr)
            return 1
        if own:
            print(f'done_test passed: {own}')
        elif affected and not docs:
            print(f'affected tests passed: {affected} (the merge runs the whole gate)')
        elif c.run['test'] and not docs:
            print(f'gate passed: {c.run["test"]}')
    if not a.no_test and unblock_on_pass(a, capped, key, docs):
        print(f'gate passed on {a.id} after its failed gates: marked done, not blocked')
    if a.blocked or not a.no_test:  # a pass, or a block: the next session on it starts its count afresh
        fails(cwd, a.id, reset=True)
    if not a.blocked and not a.no_test and not docs:  # F856: fail now, with context, not in the merge queue
        from agent_runner import done_premerge
        if done_premerge.run(cwd, a.id):
            return 1

    if not a.blocked:
        lesson_ask(a.id, c)
    if not c.plan_external:
        return record(a, c)
    with plansync.locked(c):  # after the gate: a gate can take an hour, and the lock holds every plan edit
        plansync.pull(c, force=True)
        return record(a, c)


# F467a: a skipped check whose reason is a missing tool or a click must say what was tried first.
_MISSING_TOOL = re.compile(r'\b(no|not|missing|without|lacks?|lacking|unavailable|cannot|can\'t|couldn\'t|could not)\b'
                           r'.{0,40}\b(tool|librar(?:y|ies)|browser|chromium|playwright|selenium|screenshot|harness|'
                           r'fixture|headless|emulator|simulator)'
                           r'|\bnot installed\b|\b(click|tap|by hand|manual(?:ly)?|visual(?:ly)?|eyeball)\b', re.I)
_TRIED = re.compile(r'\b(tried|attempted)\b|\b(added|built|ran) (a|an|the|it)\b'
                    r'|\b(another|other) os\b|real (hardware|device|phone)|\b(login|log in|2fa|iphone|android|'
                    r'windows|macos|a person)\b', re.I)


def skipped_check_refusal(skipped: list, prog: str = 'done') -> str | None:
    """Why `done` refuses a --skipped-check, or None: one that blames a missing tool or a click names what was tried."""
    for s in skipped:
        if _MISSING_TOOL.search(s or '') and not _TRIED.search(s):
            return (f'{prog}: --skipped-check {s!r} blames a missing tool or a click. First add or install what checks '
                    f'it here (screenshot steps in the browser tests, a test library, a fixture that opens the state, '
                    f'`run shot`), look at the result and note it in the journal; skip only what nothing on this '
                    f'machine can check (another OS, real hardware, a login), and say what you tried: '
                    f'--skipped-check "<check>: tried <what>, needs <what this machine lacks>". Nothing ticked.')
    return None


# F834b: a check that cannot run unattended (an hour-long wait, a soak, a real device) goes by hand, not Needs you.
_UNATTENDED = re.compile(r'\b(hours?[- ]long|an? hours?|\d+\s*(h|hrs?|hours?)\b|overnight|all[- ]day|days?[- ]long|'
                         r'soak|long[- ]running|wait(s|ing)? (for )?(an? )?hours?|T195)', re.I)


def unattended_by(skipped: list, by: list) -> list:
    """F834b: `by` with each `runner` check that cannot run unattended (hour-long waits) turned to `person`."""
    return [('person' if b == 'runner' and _UNATTENDED.search(s or '') else b) for s, b in zip(skipped or [], by or [])] \
        + list(by or [])[len(skipped or []):]


def lesson_ask(tid: str, c) -> None:
    """F414: print the lesson question when something went wrong in `tid`; never stops `done`."""
    try:
        ls = plan.lines(c.todo)
        item = '\n'.join(plan._item_block(ls, plan._find(ls, tid)))
    except (OSError, SystemExit, ValueError, IndexError):
        item = ''
    if q := lessons_ask.ask(c.root, tid, item, c):
        print(q, file=sys.stderr)


def changelog_line(root: Path, line: str, tid: str) -> bool | None:
    """F683: put `- <line> (<tid>)` first under `## Unreleased` in root/CHANGELOG.md (made when missing);
    False when the line is there already, None when the project has no CHANGELOG.md."""
    line = line.strip().removeprefix('- ').strip()
    if f'({tid})' not in line:
        line = f'{line} ({tid})'
    entry = f'- {line}'
    f = Path(root) / 'CHANGELOG.md'
    if not f.is_file():
        return None
    text = f.read_text(encoding='utf-8')
    if entry in text.splitlines():
        return False
    m = re.search(r'^## Unreleased[^\n]*\n', text, re.M)
    if not m:
        h = re.search(r'^## ', text, re.M)
        at = h.start() if h else len(text)
        head = text[:at].rstrip('\n') + '\n\n'
        text = head + '## Unreleased\n\n' + entry + '\n\n' + text[at:].lstrip('\n')
    else:
        rest = text[m.end():]
        text = text[:m.end()] + '\n' + entry + '\n' + (rest[1:] if rest.startswith('\n') else rest)
    f.write_text(text.rstrip('\n') + '\n', encoding='utf-8')
    return True


def record(a, c) -> int:
    """Tick (or block) the task, commit, push the branch. A plan outside the repo is published on its own,
    after the code commit; in a runner's slot its tick waits for the merge to land (`runner.land_tick`)."""
    cwd = c.root
    kept = {p: p.read_bytes() for p in (c.todo, c.done, plan.long_form(c.plan_dir, a.id)) if p.exists()}
    later = c.plan_external and not a.blocked and (finished_mark() is not None or c.pr)  # F419: a take's too
    again = not a.blocked and ticked(a.id, c)  # B172: `done` ran before; more work on top, or its mark is gone
    if a.artifact and not a.blocked and not again:
        journal_link(c, a.id, a.artifact)
        if plan_concepts.concept(a.id) and (kept_copy := keep_page(c, a.id, getattr(a, 'page', None))):
            print(f'kept a copy of the page: {kept_copy}')
        if plan_concepts.concept(a.id):
            bid = plan_concepts.concept_done(a.id, a.artifact)
            print(f'{bid} filed to build it, blocked until a person approves an option '
                  f'(`plan approve {a.id} "option B: …"`)')
        else:
            plan.note(a.id, f'page: {a.artifact}')
    if a.blocked:
        plan.block(a.id, a.blocked, after=None if a.after is None else [t for t in a.after.split(',') if t],
                   keep_ask=True, **({} if a.until is None else {'until': a.until.split(',')}))
        print(f'blocked {a.id}')
        if said := asks.long_line(a.id, a.blocked, c):  # F156
            print(f'note: {said}')
    elif again:
        print(f'{a.id} is already ticked')
    elif later:
        (plansync.ticks(c) / a.id).touch()
        print(f'{a.id} is ticked in {c.plan_dir} once ' + ('a person merges its pull request' if c.pr else 'its merge lands'))
    else:
        plan.tick(a.id)
        print(f'ticked {a.id}')
    if not a.blocked and getattr(a, 'ready', None):  # F445b: listed under Needs you once it lands
        from agent_runner import ready
        ready.keep(c, a.id, a.ready, getattr(a, 'ready_link', ''))
        from agent_runner import page_asked
        if shots := page_asked.ready_shots(c, a.id, cwd):  # B1194: the pictures it added show on its card
            print(f'{ready.item_id(a.id)} shows the {len(shots)} pictures {a.id} added')
        print(f'{ready.item_id(a.id)} lists under Needs you once {a.id} lands: {a.ready}')
    if not a.blocked:  # F570: partial, not possible, a skipped check or leftover state asks the person
        from agent_runner import outcome
        o = outcome.from_flags(getattr(a, 'result', None), getattr(a, 'skipped_check', []),
                               unattended_by(getattr(a, 'skipped_check', []), getattr(a, 'by', [])),
                               getattr(a, 'leftover', None), getattr(a, 'filed', None), getattr(a, 'next', None),
                               getattr(a, 'did', None), getattr(a, 'reproduced', None))
        if said := outcome.on_done(c, a.id, a.message, o):
            print(said)

    g = partial(git, cwd=cwd)

    def untick() -> int:  # nothing committed: the plan as it was, so `done` can run again
        g('reset', '-q')
        for p, b in kept.items():
            p.write_bytes(b)
        if later:
            (plansync.ticks(c) / a.id).unlink(missing_ok=True)
        return 1

    if g('add', '-A').returncode:
        print('git add failed', file=sys.stderr)
        return untick()
    if (own := own_output(cwd)) and g('reset', '-q', '--', *(f':(top,literal){f}' for f in own)).returncode:
        print(f'git reset failed on {", ".join(own)}', file=sys.stderr)
        return untick()
    from agent_runner import runner_files as RF  # B1007: the runner's notes files never go in a task's commit
    RF.keep_notes_ignored(Path(g('rev-parse', '--show-toplevel').stdout.strip() or cwd), RF.notes_prefix(c))
    if (mine := RF.staged(cwd, RF.notes_prefix(c))) and \
            not g('reset', '-q', '--', *(f':(top,literal){f}' for f in mine)).returncode:
        print(f'left out the runner\'s own file(s) under [run] notes: {", ".join(mine[:6])}')
    if back := keep_plan(a.id, c):  # B999a
        print(f'put back in {c.todo.name} from HEAD (the staged plan had lost them): {", ".join(back)}')
    if not g('diff', '--cached', '--quiet').returncode:
        print('nothing to commit (the tick was already committed?)')
        if not a.no_test and not getattr(a, 'docs', False):
            mark_tested(a.id, c)
        push_task(c)
        return finished(c, a)
    message = a.message
    if not c.run['include_task_id_in_commit']:
        prefix = f'{a.id}:'
        if message.startswith(prefix):
            message = message[len(prefix):].lstrip(' \t')
    if (r := g('commit', '-qm', message)).returncode:
        print(f'git commit failed: {r.stderr.strip()}', file=sys.stderr)
        return untick()
    if not a.no_test and not getattr(a, 'docs', False):  # what the gate passed on, so a merge that differs from it only in [run] untested skips it
        mark_tested(a.id, c)
    print(g('log', '-1', '--oneline').stdout.strip())
    push_task(c)
    return finished(c, a)


def kept_back(head: str, staged: str, done: str, tid: str) -> tuple[str, list[str]]:
    """B999a: `staged` (a TODO.md) with every top-level task of `head` that neither `staged` nor `done` names put
    back, with its indented lines, before the next task of `head` that is still there (else at the end). `tid`, the
    task being done, is never put back. Returns the text and the ids put back."""
    have = {m.group(3) for t in (staged, done) for ln in t.splitlines() if (m := plan.ITEM.match(ln))}
    hl, out = head.splitlines(keepends=True), staged.splitlines(keepends=True)
    lost, back = [], []
    for i, ln in enumerate(hl):
        m = plan.ITEM.match(ln)
        if not m or m.group(1):
            continue
        tid2 = m.group(3)
        if tid2 not in have and tid2 != tid:
            block = [x if x.endswith('\n') else x + '\n' for x in plan._item_block([x.rstrip('\n') for x in hl], i)]
            lost.append(block)
            back.append(tid2)
        elif tid2 in have and lost:
            at = next((j for j, x in enumerate(out) if (n := plan.ITEM.match(x)) and n.group(3) == tid2), None)
            if at is not None and not plan.ITEM.match(out[at]).group(1):
                out[at:at] = [x for b in lost for x in b]
                lost = []
    if lost:
        if out and not out[-1].endswith('\n'):
            out[-1] += '\n'
        out += [x for b in lost for x in b]
    return ''.join(out), back


def keep_plan(tid: str, c) -> list[str]:
    """B999a: after `git add`, before the commit: the tasks HEAD's TODO.md has that the staged plan lost (a stale
    read of the plan) are put back from HEAD and staged again. Only for a plan inside the repo."""
    cwd = c.root
    try:
        rel = [str(Path(p).resolve().relative_to(Path(cwd).resolve())) for p in (c.todo, c.done)]
    except ValueError:
        return []
    show = lambda ref: (r.stdout if not (r := git('show', ref, cwd=cwd)).returncode else None)
    head, staged = show(f'HEAD:{rel[0]}'), show(f':{rel[0]}')
    if head is None or staged is None:
        return []
    text, back = kept_back(head, staged, show(f':{rel[1]}') or '', tid)
    if back:
        Path(c.todo).write_text(text, encoding='utf-8')
        git('add', '--', rel[0], cwd=cwd)
    return back


def own_output(cwd: Path) -> list[str]:
    """B224: the staged files this command's own stdout or stderr goes to (`run done … > done.log 2>&1`): never part
    of the work. Paths from the top of the worktree."""
    ids = set()
    for fd in (1, 2):
        try:
            st = os.fstat(fd)
        except OSError:  # closed
            continue
        if stat.S_ISREG(st.st_mode) and st.st_ino:  # no inode: a file system that cannot say which file it is
            ids.add((st.st_dev, st.st_ino))
    if not ids:
        return []
    top = Path(git('rev-parse', '--show-toplevel', cwd=cwd).stdout.strip())
    out = []
    for f in git('diff', '--cached', '--name-only', '--no-renames', '-z', cwd=cwd).stdout.split('\0'):
        try:
            st = os.stat(top / f, follow_symlinks=False) if f else None
        except (OSError, ValueError):  # deleted, or a name this system cannot hold
            continue
        if st and (st.st_dev, st.st_ino) in ids:
            out.append(f)
    return out


def mark_tested(tid: str, c) -> None:
    """`done` passed on HEAD. With `[run] done_test` that was not the gate, so PARTIAL says so first and the merge
    runs it (`gate_passed_on`)."""
    partial = c.run['done_test'] or c.run.get('affected_tests')  # F549: affected tests are not the whole gate
    git('update-ref', *([PARTIAL + tid, 'HEAD'] if partial else ['-d', PARTIAL + tid]), cwd=c.root)
    git('update-ref', TESTED + tid, 'HEAD', cwd=c.root)


def gate_passed_on(tid: str, cwd: Path) -> str:
    """The tree `done`'s whole gate passed on, '' when none, or only `[run] done_test` (F178) did."""
    at = lambda ref, kind: git('rev-parse', '-q', '--verify', f'{ref}{tid}^{{{kind}}}', cwd=cwd).stdout.strip()  # noqa: E731
    commit = at(TESTED, 'commit')
    return '' if not commit or commit == at(PARTIAL, 'commit') else at(TESTED, 'tree')


def push_task(c) -> None:
    """Push the branch this worktree is on (never the shared one) and say what became of it."""
    cwd = c.root
    here = git('branch', '--show-current', cwd=cwd).stdout.strip()
    if here and (line := push(cwd, here)):
        print(line)
    elif here and c.approve:
        print(f'{here} not pushed: [run] approve is on, so it stays here until a person approves it')
    elif here and (gone := missing_remote(cwd)):
        print(f'{here} not pushed: no remote {gone}')
    elif here and (remote := c.push_remote) and shared_branch(cwd, remote, here):
        print(f'{here} is not pushed: done only pushes a task branch (git push {remote} {here} to publish)')


def ticked(tid: str, c) -> bool:
    """`done` already ticked `tid`: the tick is in this branch's last commit; for a plan outside the repo, in the
    plan itself, or left for the runner to make once the merge lands."""
    if not c.plan_external:
        texts = [git('show', f'HEAD:{p.relative_to(c.root).as_posix()}', cwd=c.root).stdout for p in (c.done, c.todo)]
    elif (plansync.ticks(c) / tid).exists():
        return True
    else:
        texts = [p.read_text(encoding='utf-8') for p in (c.done, c.todo) if p.exists()]
    return any(not m.group(1) and m.group(2) == 'x' and m.group(3).rstrip('.') == tid
               for t in texts for l in t.splitlines() if (m := plan.ITEM.match(l)))


def tested_tick(tid: str, c=None) -> bool:
    """`tid` is ticked and the commit its gate passed on is HEAD: `done` succeeded here, whatever became of the
    slot's mark (B172)."""
    c = c or cfg()
    ref = git('rev-parse', '--verify', '-q', TESTED + tid, cwd=c.root).stdout.strip()
    return bool(ref) and ref == git('rev-parse', 'HEAD', cwd=c.root).stdout.strip() and ticked(tid, c)


def cut_off(rc: int | None) -> bool:
    """B879: a gate exit that means it was killed or ran out of time, not that a test failed."""
    return rc is None or rc < 0 or rc in (124, 137, 143)


def unblock_on_pass(a, capped: bool, key: str, docs: bool) -> bool:
    """B879: a --blocked `done` that the failed-gate cap forced, whose full gate then passed, marks the task done
    instead: drop the block. True when it did. A block that asks a person (CONFIRM, DECIDE, BLOCKED) or waits on
    a task or a check stays."""
    if (not (a.blocked and capped and key == 'test' and not docs) or a.after or a.until
            or re.match(r'\s*(CONFIRM|DECIDE|BLOCKED):', a.blocked)):
        return False
    a.blocked = a.after = a.until = None
    return True


def fails_file(cwd: Path, tid: str) -> Path | None:
    """Where `tid`'s failed gates are counted: in this worktree's own git dir, so slots never share a count. A line
    `<count> <content hash>` per failure. None outside a repository."""
    r = git('rev-parse', '--absolute-git-dir', cwd=cwd)
    return None if r.returncode else Path(r.stdout.strip()) / 'agent-runner' / 'failed-gates' / tid


def last_fail(f: Path | None) -> tuple[int, str]:
    """The count and content hash of the last failure in `f`; (0, '') when none."""
    try:
        n, _, content = f.read_text().strip().splitlines()[-1].partition(' ') if f else ('0', '', '')
        return int(n), content
    except (OSError, ValueError, IndexError):
        return 0, ''


def fails(cwd: Path, tid: str, add: bool = False, reset: bool = False, content: str = '') -> int:
    """The failed `done` gates counted for `tid` in this worktree: `add` one that ran on `content`, or `reset` to
    none (a pass, or a block). The count after."""
    f = fails_file(cwd, tid)
    if f is None:
        return 0
    if reset:
        f.unlink(missing_ok=True)
        return 0
    n = last_fail(f)[0]
    if add:
        n += 1
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open('a') as fh:
                fh.write(f'{n} {content}\n')
        except OSError:
            pass
    return n


def content_hash(cwd: Path) -> str:
    """The tree of this worktree's files as they are (uncommitted and untracked too, ignored ones not), so a commit
    of the same files does not change it. Made in a copy of the index; the real one is not touched. '' on failure."""
    r = git('rev-parse', '--absolute-git-dir', cwd=cwd)
    if r.returncode:
        return ''
    real = Path(r.stdout.strip()) / 'index'
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / 'index'
        env = {**os.environ, 'GIT_INDEX_FILE': str(index)}
        try:
            if real.exists():
                shutil.copy2(real, index)  # with its mtime, by which git knows an entry it must read again
        except OSError:
            return ''
        if git('add', '-A', cwd=cwd, env=env).returncode:
            return ''
        return git('write-tree', cwd=cwd, env=env).stdout.strip()


BLOCK_WHY = '<the name of the failing test or check: why + what unblocks it>'


def gate_limit(a, cwd: Path) -> str | None:
    """B186: why `done` refuses at MAX_FAILS failed gates, or None. Content changed since the last failure gets one
    more gate, and until that ran a CONFIRM block is refused: it asks a person to mark done what a gate decides."""
    n, content = last_fail(fails_file(cwd, a.id))
    if n < MAX_FAILS:
        return None
    if a.blocked:
        if n > MAX_FAILS or not re.match(r'\s*CONFIRM:', a.blocked):
            return None
        return (f'{PROG}: the test gate failed {n} times on {a.id}, and a person cannot confirm a gate. Once it is '
                f'fixed, run {PROG} without --blocked: changed files get one more gate\n    {PROG} {a.id} "<msg>"\n'
                f'If it is not fixed, block with --blocked "{BLOCK_WHY}". Nothing blocked.')
    if a.no_test or n == MAX_FAILS and not (content and content == content_hash(cwd)):
        return None
    again = ('a fourth is not run on unchanged files. Fix it and run it again (one last gate), or commit'
             if n == MAX_FAILS else 'no more are run until it is blocked. Commit')
    return (f'{PROG}: the test gate failed {n} times on {a.id}: {again} what is solid and\n'
            f'    {PROG} {a.id} "<msg>" --blocked "{BLOCK_WHY}"\nNothing ticked.')


def finished(c=None, a=None) -> int:
    """Publish a plan kept outside the repo; tell the slot's stop waiter this task is done, so a leftover
    background command can't hold the slot."""
    if c and c.plan_external and (out := plansync.publish(c, f'{a.id}: {a.message}')):
        print(out, file=sys.stderr)
    if c and a and not a.blocked:
        from agent_runner import control_settled  # F160: a take's own landing is not told to its session
        control_settled.done_by(c, a.id)
    if (m := finished_mark()) and session_settled(m, a.id if a else ''):
        m.touch()
    return 0


def session_settled(mark, tid: str) -> bool:
    """B1303: whether every task of this slot's session is now done or blocked. A combined session
    (`AGENT_RUNNER_TASKS`: the lead and its partners) is settled only at its last task's `done`: until then the
    slot's finished mark stays absent, so the stop hook still gives its background commands their grace.
    The ids done so far are kept beside the mark, under the session's task list, which starts it afresh."""
    tasks = [t for t in os.environ.get('AGENT_RUNNER_TASKS', '').split(',') if t]
    if len(tasks) < 2 or not tid:
        return True
    ids = mark.with_name(mark.name + '.ids')
    head = ','.join(tasks)
    try:
        lines = ids.read_text().splitlines()
    except OSError:
        lines = []
    have = set(lines[1:]) if lines[:1] == [head] else set()
    have.add(tid)
    if set(tasks) <= have:
        ids.unlink(missing_ok=True)
        return True
    ids.write_text('\n'.join([head, *sorted(have)]) + '\n')
    return False




def drop_leftovers(tid: str, cwd: Path) -> list[str]:
    """B1139: once task `tid` has landed, the leftover/<tid> branches (and -2, -3 …) the runner saved its earlier
    sessions' work on are spent (the retry brought their files over): drop them here and on `[git] push`.
    Returns the lines to print."""
    import re
    from agent_runner.gitops import drop_remote
    refs = git('for-each-ref', '--format=%(refname:short)', f'refs/heads/leftover/{tid}',
               f'refs/heads/leftover/{tid}-*', cwd=cwd).stdout.split()
    out = []
    for r in refs:
        if not re.fullmatch(rf'leftover/{re.escape(tid)}(-\d+)?', r):
            continue
        if not git('branch', '-D', r, cwd=cwd).returncode:
            out.append(f'dropped {r}: {tid} landed')
        if line := drop_remote(cwd, r):
            out.append(line)
    return out


def held_elsewhere(tid: str, cwd) -> str:
    """B1339: the other worktree that has task/<tid> checked out (a take, a slot), when `done` runs in a checkout
    on another branch (the main checkout, say): its commit there would hold the tick and not the work."""
    if git('branch', '--show-current', cwd=cwd).stdout.strip() == f'task/{tid}':
        return ''
    here, path = Path(cwd).resolve(), ''
    for ln in git('worktree', 'list', '--porcelain', cwd=cwd).stdout.splitlines():
        if ln.startswith('worktree '):
            path = ln[len('worktree '):]
        elif ln == f'branch refs/heads/task/{tid}' and path and Path(path).resolve() != here:
            return path
    return ''


def spare_refusal(tid: str, c, cwd) -> str | None:
    """F823b: why `done` refuses a (spare) task whose diff (committed, staged, or new files) has product code in it."""
    from agent_runner import spare_prompt
    try:
        ls = plan.lines(c.todo)
    except OSError:
        return None
    if not spare_prompt.is_spare(tid, ls):
        return None
    base = stale.base_of(c, tid)
    names = git('diff', '--name-only', base, cwd=cwd).stdout.splitlines()
    names += git('ls-files', '--others', '--exclude-standard', cwd=cwd).stdout.splitlines()
    rel = '' if c.plan_external else os.path.relpath(c.plan_dir, c.root).replace(os.sep, '/')
    return spare_prompt.refusal(tid, names, rel, PROG, ls)
