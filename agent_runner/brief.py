"""What an agent session is told: the slot prompt (`PROMPT`, `OTHERS`, …, `prompt_for`) and the paragraphs
for reviews, asks and pick sheets it may carry."""

from __future__ import annotations

import os
import re
from pathlib import Path

from agent_runner import plan_brief
from agent_runner import plan_concepts
from agent_runner import plan_split
from agent_runner import spare_prompt
from agent_runner import audit, pitch, plan as P, shared_tools
from agent_runner.gitops import missing_remote
from agent_runner.guide import GLOSSARY, OWN_FILES, SAFE_SHELL, SPLIT_FILES, VERIFY
from agent_runner.guide_text import LOOKUP_NAMES  # F777
from agent_runner.state import C, default_branch, git, log, ROOT

# F643: checks get run, not skipped; and a task's Check is one this machine can run.
RUN_CHECKS = ('Run the checks, do not skip them: before you write `check skipped`, build or use a way to run the check '
              'here: `{runner} shot <url-or-file> --width 390 [--dark]` takes a headless chromium screenshot of a page '
              '(the demo project, the live run page, a built file) at that width and reports sideways overflow (1280 '
              'for a desk); or a test harness, a simulated sandbox, a local server. When a look cannot be checked with '
              'the tools here, first add or install what checks it in the project (screenshot steps in its browser '
              'tests, a missing test library, a fixture that opens the state), look at the pictures and record the '
              'check in the journal. Skip only a check that needs what this machine truly lacks (a login, a device, a person), '
              'or another OS, real hardware, and name that and what you tried on the `check skipped:` line: `done` '
              'refuses a skipped check that blames a missing tool or a click without saying what was tried. '
              'When you file or plan a task (`plan add`, a goal, a concept\'s build), give it a Check the runner can '
              'run on this machine; one that needs a login, a device or a person only when the person said so.')


# F886: a fix in the runner's own settings is the agent's to make, not a Needs you item for the person.
FIX_SETTINGS = ('Fix runner settings yourself: when the fix is a setting of this project\'s runner, make it rather than '
                'block or ask the person to. runner.local.toml (this machine\'s settings, git-ignored) lives only in the '
                'main checkout, at {local_settings}: edit that one file in place (add, change or delete a key or a '
                'whole table), the one edit there you may make, and say what you changed and why in the journal. '
                'runner.toml is committed: change it on this branch like any file. `{runner} settings` lists every key. '
                'Block only for what you truly cannot do: a secret, a login, a physical check or a person\'s choice.')

PROMPT = """Unattended run: nobody is here to answer in this chat, so never ask a question here — decide, write \
down why, and go on. Only for what you truly cannot decide or check, `{runner} ask` (below).

Do the one task named at the end of this brief, and nothing else; `<ID>` below stands for its id. You are in a git \
worktree on branch task/<ID>: commit this repo's work here only. Never \
touch the main checkout (but its runner.local.toml, below), and never merge, rebase or push the main branch. {publish}
{others}
Rules: {rules}. {test} """ + GLOSSARY + """
{journal}
Finish with `{runner} done <ID> "<commit message>"`. It runs the test gate, ticks the task, commits and \
pushes, and it refuses to tick when the gate fails. Run it, and any whole test suite, as a background command \
and wait for it to end: beside the other slots a gate can outlast your own command time limit, and one cut \
off there commits nothing. Run one at a time: start another only once the first has ended. When the project \
keeps a CHANGELOG.md, give `done` its line as `--changelog "Added/Changed/Fixed: ..."`: it writes the line under \
Unreleased itself, so never read CHANGELOG.md.

A command stopped for low memory ("the system is running low on memory ... start it again only when asked") is \
never a reason to `ask` or to block, and never a decision for the person: this is their standing go-ahead to run it \
again. Commit what is solid, run `{runner} wait-for memory`, and do what it says: either memory is free and you run \
the command again, or you stop, your slot is given up, and this session goes on by itself once memory is free.

If you are stuck (a tool hangs, the same fix fails twice, it needs a human, about 20 minutes with no \
progress), commit what is solid and run `{runner} done <ID> "<msg>" --blocked "<why + what would unblock \
it>"`, then stop. If all it waits on is another task landing (its code is not on the main branch yet), add \
`--after <ID>[,<ID>]`, and the run reopens it the moment those merge; a WHY that waits on a task takes no label. If it waits on a person, start WHY with \
what you ask of them: `CONFIRM: <what to check by hand>`, `DECIDE: <the question or choice>` or `BLOCKED: \
<the access, login or fix only a person can make>`, then one short sentence, at most about 100 characters, and the link if there is one; the rest \
goes in the ask file (under "What you ask of a person"). It lists under Needs you until they answer. `CONFIRM:` is only for a check by hand you cannot do yourself, never \
to have a finished task marked done: run `done` without `--blocked` for that. Before a `BLOCKED:` on access, check what this machine already has \
and try it: `gh auth status`, `wrangler whoami`, the service's own CLI login, `ssh -T`, and \
~/.claude/ACCESS.md if it exists; the `BLOCKED:` line then names, after what the person does, the exact command that failed and its error \
(e.g. `BLOCKED: Log in to Cloudflare again; wrangler OAuth login cannot change Workers Builds settings: Authentication error`).

When the task's deliverable is itself for a person's eyes outside the code (a video, pictures, a post, a document), add \
`--ready "<what is ready: what to do>"` (e.g. "Showcase video is ready: watch it"; `--ready-link <URL>` for where it is) \
to `done`: the task still ticks, and once it lands the person answers it under Needs you; its pictures or video go in \
the ask file named `ready-<ID>.json`. Not for a check's screenshots, nor beside a concept page or a `CONFIRM:`.

Say honestly how the task ended, with `done`'s flags (lines in the commit message are not read): \
`--result fixed|partial|not-possible`; for each check you could not run, `--skipped-check "<the check>" --by \
person|device|runner` (who can run it: `person` or `device` go on one 'try these by hand' list, `runner` asks the \
person why it was skipped); `--did "<one line of what was done>"`. Put a device or other state back as it was \
before `done`; what you leave behind goes in `--leftover "<state>"` (e.g. `--leftover "phone keeps the experiment \
build"`): kept in the task's history, not a card. Anything but fixed asks the person under Needs you with your journal's first lines \
(`partial` means work left undone, not 'not verified by hand': `done` refuses a partial without `--filed <the \
follow-up ids you filed>` or `--next "<the next idea>"`); give the next idea as `--next` whenever you have one. A release (V) task \
does not report the release workflow or `gh release view` as a skipped check: that runs after the merge, and the \
runner checks it by itself.

Once `done` has run (or `done --blocked`), run `{runner} finish "<one line: what you did>"` and stop: it \
records the summary and ends this session at once. If you hit a question only a person can answer and the work \
should go on afterwards with what you know now, run `{runner} ask "<the question, with what you recommend, one short sentence>"` \
(the rest in the ask file) and stop: the task is parked under Needs you with your worktree as it is, and the person's answer comes back as the \
next message of this same session. Your AskUserQuestion tool is off; `ask` is the only way to ask. To show \
the person a page (a concept's options, a report), run `{runner} publish-page <the HTML file>`: the run page \
shows it, and it prints the page's claude.ai URL.

""" + VERIFY + """ What you do hand over, write in short steps (under "What you ask of a person").
""" + LOOKUP_NAMES + """

""" + RUN_CHECKS + """

""" + FIX_SETTINGS + """

A usage limit is not being stuck: the session waits for the reset and carries on, so do not block the task.

Wait for and stop only processes you started, by the pid you kept (`$!`): `wait` on it, `kill` it. Never \
match processes by a command-line pattern (`pgrep -f`, `pkill -f`, `ps | grep`/`awk`, `killall`): a wait \
loop's pattern matches the loop itself and never ends, and every agent's command line holds this whole \
prompt, so a pattern kill can end the other sessions on this machine. Every wait gets a time limit \
(`timeout 600 <cmd>`, or a deadline in the loop): a loop waiting for a line that a dead process will never \
print runs for ever. Search where the thing can be, not the whole disk (`find /`).

""" + SAFE_SHELL + """ Delete only inside your worktree.

{followups}"""

# F103: what differs from task to task comes after PROMPT, the task's own brief last, so every slot's first turn
# starts with the same text and the model's prompt cache is reused across slots and tasks.
TASK_PROMPT = """\
Your task is {tid}: `<ID>` above is {tid}, and your branch is task/{tid}.
{earlier}{extra}"""

BRIEF_LAST = """\
The task's brief (`{runner} plan brief {tid}`) follows, so don't gather it again.

{brief}"""

FOLLOWUPS = """\
The task list is a tool, not a file to read whole: `{runner} plan` lists the tasks, `{runner} plan <ID>` \
shows one, and `{runner} plan add <KIND> "<text>" --files a,dir/** [--after ID] [--test name] [--pri LEVEL]` files a \
follow-up you find but must not do now: `--files` the files it will change (the run keeps running tasks apart \
by them; name the exact test file, not `tests/**`), `--after` the ids it must wait for; the text is never read for files or ids. Never hand-edit a checkbox. KIND is the id letter for the kind of work: {kinds}. LEVEL is where it queues: \
`critical` only when it breaks or blocks other work (it goes ahead of everything, so its text says what it \
breaks); `high` only when a person asked for high priority (after critical, ahead of the rest); `normal`, the default, after the work a person queued; `low` for a check or a small tidy-up, after \
normal; `later` for big future work, parked for a person to schedule and never started by a run. To split \
your own task, give its id as KIND (`plan add P17 …` files P17a, P17b…), which keeps its place in the queue. `plan add` \
refuses (exit 3, nothing filed) when an open task looks like the same work: `plan note` that task instead, or add again \
with `--force` if it really is different work. A test that \
fails under load and passes alone is a bug in the test: if one gets in your way, make it robust (what it \
races, not a longer timeout), or file it as critical.
Reference material you write for later sessions (module lists, how-tos, findings) goes in the files \
`{runner} plan "<section>"` searches, under its own heading, not in the rules file every session loads.
"""

OTHERS = ('Other agents are working on other tasks at the same time, in other worktrees. Keep your changes '
          'local: add functions and new files, and don\'t move, rename or reformat code you did not come '
          'for, so the merges stay clean.\n')

PUBLISH = ('When your session ends, the runner merges your branch, tests the merge and publishes it. `{runner} '
           'done` pushes task/{tid} for you, which is the one copy of your work that is not on this disk. Commits '
           'you make in other repositories (a dependency or sibling repo the task needed) are pushed as usual; '
           'never publish beyond git (releases, uploads, stores) unless the task says to.')
NO_REMOTE = ('When your session ends, the runner merges your branch and tests the merge. This repository has no '
             'remote `{remote}` (`[git] push`), so nothing is pushed: your commits and the merge stay on this disk. '
             'Commits you make in other repositories (a dependency or sibling repo the task needed) are pushed as '
             'usual; never publish beyond git (releases, uploads, stores) unless the task says to.')


def no_remote_line(remote: str) -> str:
    """The run's one log line when `[git] push` names a remote this repository does not have (B70)."""
    return (f'[git] push = {remote}: no such remote here, merges stay local; '
            f'git remote add {remote} <url> to publish')


APPROVE = ('When your session ends, the runner merges your branch and tests the merge. A person approves it before it '
           'is pushed (`[run] approve`), so nothing is pushed yet, and `{runner} done` pushes nothing: never run '
           '`git push` in this repository. Commits you make in other repositories (a dependency or sibling repo the '
           'task needed) are pushed as usual; never publish beyond git (releases, uploads, stores) unless the task '
           'says to.')
PR_MODE = ('When your session ends, the runner tests your branch with main merged in, pushes it and opens a pull request '
           '(`[git] pr`). A person merges that: the runner never merges and never pushes main, and neither do you, with '
           '`git` or `gh`, in this repository. Commits you make in other repositories (a dependency or sibling repo the '
           'task needed) are pushed as usual; never publish beyond git (releases, uploads, stores) unless the task says to.')
PR_PROMPT = ('Before `done`, write `{path}` for the person who reviews the pull request, as JSON: "what": what it changes; '
             '"why": why; "try": how to try it; "risk": what it might break. `done` refuses without all four, or without '
             'the `review: …` line that ends its message.')
PITCH_PROMPT = ('Before `done`, write `{path}` for the person who approves the push: they use the product, and do not '
                'review code. JSON, plain words, no code talk; `backticks` show as code. "title": a short name for the '
                'change, 60 characters at most; "what": what it changes for '
                'them; "why": why they would want it; "try": how to try it now (the page or command to open); "risk": '
                'what it might break; and for a change to a screen "before" and "after": words, or the name of an '
                'image you put beside that file. `done` refuses without the first four.')
# F634: with approve to push off, the same file, for the task's Landed card in History: no push waits on it
SUMMARY_PROMPT = ('Before `done`, write `{path}` for the person who reads what landed in History: they use the product, '
                  'and do not review code. JSON, plain words, no code talk; `backticks` show as code. "what": what it '
                  'changes for them; "why": why they would want it; "decisions": the choices you made that the brief '
                  'left open, and why; "try": how to try it now (the page or command to open); "risk": what it might '
                  'break.')
DECISIONS = ' Add "decisions": the choices you made that the brief left open, and why.'  # F634
NO_PUSH = ('When your session ends, the runner merges your branch and tests the merge. Pushing is off for this '
           'run: never run `git push`, here or in any other repository, and never publish anything else '
           '(releases, uploads, stores). A human reviews and pushes.')


def plan_at(cwd: Path) -> Path:
    """The plan directory a session in worktree `cwd` reads and changes."""
    return C.plan_dir if C.plan_external else cwd / os.path.relpath(C.plan_dir, C.root)


def brief_for(tid: str, cwd: Path) -> str:
    try:
        return '\n'.join(plan_brief.brief(tid, root=cwd, plan_dir=plan_at(cwd)))
    except SystemExit as e:
        # B869: a worktree started on a base older than the task (a merge ahead, a task filed on main since) has no
        # line for it in its own plan; the main checkout's plan has, so the session still gets its brief.
        if not C.plan_external and Path(cwd).resolve() != Path(C.root).resolve():
            try:
                return '\n'.join(plan_brief.brief(tid, root=cwd, plan_dir=C.plan_dir))
            except SystemExit:
                pass
        return f'({C.command} plan brief {tid} {NO_BRIEF}: {e})'


NO_BRIEF = 'produced nothing'


def brief_missing(prompt: str, tid: str, slot: int | None = None) -> bool:
    """F701: True when a session's prompt carries no brief for `tid` (its plan line was not found anywhere); with a
    `slot`, the run log says that slot does not start it."""
    gone = f'plan brief {tid} {NO_BRIEF}' in prompt
    if gone and slot is not None:
        log(f'slot {slot}: {tid} not started: its brief came back empty (no plan line for it)')
    return gone


def _leftover_line(tid: str) -> str:
    """F780: where an earlier session's uncommitted work was saved (leftover/<tid>), for the brief to start from."""
    from agent_runner.leftover_retry import brief_line
    return brief_line(tid)


def _auto_retry_line(tid: str) -> str:
    """F815: why the run started this task again by itself (its last merge failed), for the brief."""
    from agent_runner.sched import auto_retry_line
    return auto_retry_line(tid)


def prompt_for(tid: str, n: int, slots: int, cwd: Path, branch: str, model: str = '') -> str:
    """The first turn of a task's session: `[run] prompt` (a file) if set, else PROMPT, filled in.

    Placeholders a custom template may use: {tid} {n} {runner} {branch} {others} {earlier} {rules} {test}
    {journal} {extra} {followups} {brief}. Any other `{name}` is left as it is. `[run] prompt_extra` may use them too
    (a slot's own emulator, say: "KIT_PCSX2={n} is set").

    F103: the built-in prompt is the same for every task up to TASK_PROMPT (its id, an earlier attempt,
    `prompt_extra`), then the task's paragraphs and policies, and the task's brief last, so the model's prompt
    cache is reused across slots. A custom template keeps its own order.

    F132: `model` is the session's settled model; on another provider's (the harness loop, which has no Agent
    tool) the brief leaves out the docs subagent; F406e: its spec review is `run review`, a one-shot on [models] review.
    """
    r = C.run
    loop = harness_session(model)
    journal = (os.path.relpath(C.journal, C.root) if C.journal.is_relative_to(C.root) else str(C.journal)
               ).replace(os.sep, '/') if C.journal else ''

    def journal_text(t: str) -> str:
        at = (f'{journal}/{t}/notes.md (if it exists, an earlier attempt wrote it: then '
              f'{journal}/{t}/<date>-<slug>/notes.md)' if C.raw['plan']['journal_layout'] == 'id'
              else f'{journal}/<date>-{t.lower()}-<slug>/')
        return (f'\nWrite the task\'s journal as you go, in {at}: what you did, '
                f'what you tried that failed, and under **Not verified** everything you could not check, with '
                f'why (or `none`). A skipped check that is written down is useful; a silent one is a bug '
                f'nobody will find.\n' if journal else '')

    def publish(t: str) -> str:
        return (NO_REMOTE if C.push_remote and missing_remote(C.root) else PR_MODE if C.pr else APPROVE if C.approve else PUBLISH if C.push_remote
                else NO_PUSH).format(runner=C.command, tid=t, remote=C.push_remote)

    wip = not git('rev-parse', '--verify', '-q', f'refs/heads/wip/{tid}').returncode
    vals = dict(
        tid=tid, n=n, runner=C.command, branch=branch,
        publish=publish(tid),
        others=OTHERS if slots > 1 else '',
        earlier=(f'An earlier attempt that did not land is on wip/{tid} (or the newest wip/{tid}-N; `git log {branch}..wip/{tid}`, '
                 f'and the ledger line in {r["notes"]}/ledger.md says why). Read it before starting over.\n'
                 if wip else '') + _leftover_line(tid) + _auto_retry_line(tid),
        rules=rules_text(r['rules'], cwd),
        test=(f'Before its commit, `done` runs `{r["done_test"]}`, and it must pass.' +
              (f' The test gate, `{r["test"]}`, is for the merge.' if r['test'] else '')
              if r['done_test'] else f'The test gate is `{r["test"]}`. `done` runs it, and it must pass.' if r['test'] else
              'There is no test gate, so say in the commit message how you checked the work.'),
        journal=journal_text(tid),
        extra=f'\n{r["prompt_extra"].strip()}\n' if r['prompt_extra'] else '',
        brief=brief_for(tid, cwd),
    )
    vals['local_settings'] = str((ROOT / 'runner.local.toml').resolve())  # F886
    kinds, _ = P.kinds()
    vals['followups'] = FOLLOWUPS.format(runner=C.command, kinds='; '.join(f'{k} {v}' for k, v in kinds.items()))
    vals['extra'] = vals['extra'].format_map(_Keep(vals))  # `prompt_extra` may say {n}, {tid}, {runner}
    template = (ROOT / r['prompt']).read_text(encoding='utf-8') if r['prompt'] else PROMPT
    own = bool(r['prompt']) or '{brief}' in template  # a custom template, or a replaced PROMPT that places the brief
    if own:
        prompt = template.format_map(_Keep(vals))
    else:  # F103: the same text for every task first; `<ID>` stands for the id the task part names
        prompt = template.format_map(_Keep({**vals, 'tid': '<ID>', 'publish': publish('<ID>'),
                                            'journal': journal_text('<ID>'), 'earlier': '', 'extra': ''}))
    from agent_runner import glossary  # F22: name things with its terms, add new ones; nothing when it is off
    prompt = glossary.fit(prompt, 'slot', C.command, C)
    from agent_runner import voice  # F21: the person's wording, for what status and since show of this task
    prompt = voice.slot(prompt, C)
    if not own:
        prompt = f'{prompt.rstrip()}\n\n' + TASK_PROMPT.format_map(_Keep(vals))
    policies = []
    if r['include_task_id_in_commit']:
        policies.append(f'Include task ID `{tid}` at the start of the commit subject.')
    else:
        policies.append(f'Do not include task ID `{tid}` in the commit subject; task tracking is separate.')
    if not plan_concepts.concept(tid):  # F200a: a policy, so a project's own prompt template carries it too
        policies.append(f'{OWN_FILES} {SPLIT_FILES}')
        from agent_runner import outside_repo  # F782: an edit outside the repo is recorded in its setup doc
        policies.append(outside_repo.brief_rule(C).strip())
    if pitch.on(C):  # F98
        policies.append(PITCH_PROMPT.format(path=C.notes('pitches', f'{tid}.json')) + DECISIONS)
    elif not C.pr and not plan_concepts.concept(tid):  # F634: the pitch file on every run, for the Landed card
        policies.append(SUMMARY_PROMPT.format(path=C.notes('pitches', f'{tid}.json')))
    if C.pr:  # F419
        policies.append(PR_PROMPT.format(path=C.notes('pitches', f'{tid}.json')) + DECISIONS)
    if plan_concepts.concept(tid):
        prompt = f'{prompt.rstrip()}\n\n' + CONCEPT_PROMPT.format(runner=C.command, tid=tid)
    elif audit.is_audit(tid, P.lines(plan_at(cwd) / 'TODO.md')):  # F417
        prompt = f'{prompt.rstrip()}\n\n' + audit.prompt(tid, branch, cwd)
    elif spare_prompt.is_spare(tid, P.lines(plan_at(cwd) / 'TODO.md')):  # F823b
        prompt = f'{prompt.rstrip()}\n\n' + spare_prompt.prompt(tid, C.command)
    elif research_task(tid):  # F36
        prompt = f'{prompt.rstrip()}\n\n' + RESEARCH_PROMPT.format(runner=C.command, tid=tid,
                                                                   findings=findings_where())
    elif bug_task(tid):  # F648
        prompt = f'{prompt.rstrip()}\n\n' + BUG_PROMPT.format(runner=C.command, tid=tid)
    from agent_runner import brief_app_user  # F824b
    if app := brief_app_user.for_task(tid, plan_at(cwd) / 'TODO.md', C.raw):
        prompt = f'{prompt.rstrip()}\n\n{app}'
    prompt = f'{prompt.rstrip()}\n\n' + ASKS_PROMPT.format(path=C.notes('asks', f'{tid}.json'), shots=C.notes('asks', tid),
                                                        env=C.notes('asks', f'{tid}.env'), cmd=C.command)  # F156, F175, F466c
    if questionnaires_on() and not plan_concepts.concept(tid):  # F18
        prompt = f'{prompt.rstrip()}\n\n' + SHEET_PROMPT.format(
            runner=C.command, tid=tid, path=C.notes('sheets', f'{tid}.json'))
    if review_on() and not plan_concepts.concept(tid):  # a concept task changes no product code: nothing to review
        prompt = f'{prompt.rstrip()}\n\n' + review_prompt(tid, cwd, harness=loop)
    if 'docs' in subagents() and not loop:  # F101; F132: the harness loop has no subagents
        prompt = f'{prompt.rstrip()}\n\n' + DOCS_PROMPT.format(runner=C.command, tid=tid)
    prompt = f'{prompt.rstrip()}\n\n{READS_PROMPT}'  # F451
    if agent_tool() and not loop:
        prompt = f'{prompt} {SEARCH_PROMPT}'
    if big := plan_split.too_big(tid, C, plan_at(cwd) / 'TODO.md'):  # F177
        prompt = f'{prompt.rstrip()}\n\n' + SPLIT_PROMPT.format(runner=C.command, tid=tid, why=big)
    if tools := shared_tools.brief(C.command, tid):  # F168
        prompt = f'{prompt.rstrip()}\n\n{tools}'
    from agent_runner.off_limits import brief_line, names as off_names  # F854
    if off := brief_line(off_names(C.root)):
        prompt = f'{prompt.rstrip()}\n\n{off}'
    prompt = f'{prompt.rstrip()}\n\nProject policies:\n' + '\n'.join(f'- {policy}' for policy in policies)
    if not own:  # F103: the task's own text last
        prompt = f'{prompt}\n\n' + BRIEF_LAST.format_map(_Keep(vals))
    return prompt


BUDGET_STOP = ('Stop at a clean point: {tid} has used its budget ({why}). If your `{runner} done` is already '
               'running its test gate, let it finish and do nothing else. Otherwise do not run `done`: commit what '
               'is solid on task/{tid}, write in your journal what is done and what is left, then end your turn. '
               'The run parks your branch as wip/{tid}, and the task\'s next attempt starts from there.')


SPLIT_PROMPT = """\
Split {tid} first: it is too big for one session ({why}). Before any other work, choose its first part (one outcome \
that passes the gate and can be checked alone) and file each other part with `{runner} plan add {tid} "<what, why, \
how to check>" --files …` (they become {tid}a, {tid}b, … and start once {tid} has landed; `--after` another part it \
needs, never {tid}). """ + SPLIT_FILES + """ Nothing the task asks for may be lost between them. Then `{runner} plan edit {tid} "<the first \
part's whole text>" --files <its files>`, and do only that part. Skip what an earlier attempt already did or filed."""


# F177: said once to a session past `[run] context_warn`, at a turn's end (`watch.full_message`, harness.mjs)
CONTEXT_FULL = ('From the runner, not a person: this session\'s context is {peak}k tokens, past [run] context_warn '
                '({warn}k). If your `{runner} done` is already running its test gate, let it finish and do nothing '
                'else. Otherwise: commit what is solid on task/{tid}, file the rest as a part with `{runner} plan add '
                '{tid} "<what is left, why, how to check>" --files …`, make {tid} say what you did with `{runner} '
                'plan edit {tid} "<text>" --files …`, then `{runner} done` and `{runner} finish`. This is said once, '
                'and nothing stops you if you go on.')


CONCEPT_PROMPT = """\
{tid} is a concept task: do not build it. Research the repo (the code, the plan, how similar things are done \
here) and publish one page with `{runner} publish-page <the HTML file>` that lays out the options, usually two or three: for each, \
what it looks like or does (a sketch, a mock-up or an example where that says it best), the files it touches, \
and its trade-off; then your recommendation and why. Use the real thing: when what the concept changes exists \
(a page, a view, a README), start from real screenshots of it, taken headless from the demo project or the live \
run page, in dark mode and cropped to the part that changes, and draw the options in the app's own style \
(docs/STYLE.md), a before and after for each option; a hand mock-up only for what does not exist yet. A person picks one from that page, often on a phone, so \
make it short, concrete and readable at a glance. Give each option a pick button: `{runner} pick-links {tid} A,B,C` \
prints one one-use link per option; make each a plain `<a href="<link>" target="_blank">Pick A</a>` styled as \
docs/STYLE.md's buttons (run page look, dark mode too), with the link also shown as copyable text below it, as \
the Claude app may not open it; a tap approves that option once the build waits. When it prints no links, put no \
buttons: the person picks in Concepts or Needs you on the run page. Change no product code; commit only notes you wrote (the \
journal). Finish with `{runner} done {tid} "<msg>"`: it takes the page's URL that publish-page recorded, and its \
copy at .runner/concepts/{tid}.html, which the run page shows inline (a page published some other way: add \
`done {tid} "<msg>" --artifact <the page's URL> --page <the HTML file you published>`). With no Claude Code here there is no URL: \
publish-page records the run page's copy, and `done` takes that. It is refused without a published page, and it files the build task, blocked until the person approves an option."""


RULES_INLINE = 4096  # F684: a rules file under this many bytes goes into the brief whole


def rules_text(name: str, cwd: Path | str | None = None) -> str:
    """F684: what the brief's `Rules:` says: a small rules file's own text (saves the session a read),
    else a pointer to read it first."""
    if not name:
        return 'the README, and AGENTS.md or CLAUDE.md if there is one'
    for base in (cwd, C.root):
        f = Path(base) / name if base else None
        if f and f.is_file():
            if f.stat().st_size < RULES_INLINE:
                text = f.read_text(encoding='utf-8', errors='replace').strip()
                return f'{name} follows in full, so you need not read it:\n\n{text}\n\n(end of {name})'
            break
    return f'read {name} first'


def bug_task(tid: str) -> bool:
    """F648: `tid` is a bug (B) task, which must show its bug before it fixes it."""
    return bool(re.match(r'B\d', tid or ''))


BUG_PROMPT = """\
{tid} is a bug task: reproduce first. Before you change any code, show the bug on the main branch's code: a test \
that fails on it, or a before capture (a screenshot, a log, a command's output) of what the person reported. Then \
fix it and show the same check passing, or an after capture, so the pair proves the fix. A cause you guessed and \
fixed is not the bug fixed. Which check counts: (1) an obvious code fix (a wrong line you can point to, nothing the \
person saw to recreate): fix it with a test, and pass `--reproduced obvious`; (2) anything the person saw (a page, a \
device, timing, a report that it is still broken): first a check that fails on the main branch the way they saw it, \
on the target they named (their device, browser, width), written in your journal; then the fix and the same check \
passing, and `--reproduced yes`. A test that also passes on the old code proves nothing. (3) a bug on a device you \
cannot run here: pass `--reproduced no` with `--skipped-check "<what to try and see>" --by device`; it stays under \
Needs you until the person says it is gone, and their 'still broken' brings it back. If no check fails the way they \
saw it, block and ask rather than guess. A report that repeats a ticked task (still, again, did not fix) names that \
task and says in your journal why its check missed the bug. `{runner} done` refuses a bug task with no \
`--reproduced`, a `--reproduced yes` whose journal has no line showing the check failing on main (before the \
fix), and a `--reproduced obvious` whose journal does not say why it is obvious. If you cannot reproduce the bug \
and nothing but the person's device shows it, `--reproduced no` needs that `--skipped-check ... --by device`; \
otherwise you couldn't reproduce it. Then never ask the person which build or version they run (no DECIDE for \
it): retest on the current build (the test device, the Simulator, or here); when the bug is gone there, it was \
fixed: tick it with `--reproduced no`, that `--skipped-check ... --by device`, and a journal note naming the build \
and the check you ran; when you cannot tell, re-queue it with `{runner} plan add` and a note of what you tried."""


RESEARCH_PROMPT = """\
{tid} is a research task: find out, measure or check, and change no product. Write your findings where the \
run merges them ({findings}), queue each change they call for with `{runner} plan add`, and change no code: \
a research diff that touches any other file is not merged, and the task blocks on a person instead. One \
exception: code the person's own words asked for (the task's request when a person queued it, or their change, \
answer or message to you). Make only that code, and put a line `asked for: "<their exact words, three or more>"` \
in the commit message you pass to `done`, above its last line: the merge finds those words in what they said and \
does not ask them again. If its note says a person answered `Queue them as their own task` (or `follow-up`), file \
the earlier attempt's code (on wip/{tid}) as its own task with `{runner} plan add` and commit only the findings; \
if it says `Ship them` (or `merge anyway`, or a plain yes), they accepted that code: bring it over from wip/{tid} \
with the findings.

F783: how a research task ends. Most research only finds out how something works or should be built: file its \
follow-up tasks yourself and land quietly, with no page and nothing under Needs you. When the result needs a \
person's taste or priorities (an audit with many possible fixes, a choice between directions), end on one \
findings page: a single HTML file with pictures, each finding beside its reference and the proposed fix. File \
the fix tasks with `--pri later` (parked until the person picks), publish the page with `{runner} publish-page`, \
and finish with `done --ready "<what to pick>" --ready-link <the page's URL>`, so it is listed under Needs you. \
When you cannot publish, keep the page at `journal/{tid}/findings.html` and pass that path as `--ready-link`: the \
control session publishes it when the task lands. Never a new kind for this: K covers options a person approves \
before anything is built."""


def research_task(tid: str) -> bool:
    """F36: `tid` is research by the run's own kinds (`[plan] kinds`, else plan.KINDS)."""
    return plan_concepts.research(tid, C.raw['plan'].get('kinds') or P.KINDS)


def findings_globs() -> list[str]:
    """F36: the files a research task may change, the one list the brief names and the merge checks: the plan
    directory (in the repo), the journal (in the repo), `[run] findings` and the audits' (F417)."""
    out = []
    if not C.plan_external:
        d = os.path.relpath(C.plan_dir, C.root).replace(os.sep, '/')
        out += ['TODO.md', 'DONE.md'] if d == '.' else [f'{d}/**']
    if C.journal and C.journal.is_relative_to(C.root):
        out.append(os.path.relpath(C.journal, C.root).replace(os.sep, '/') + '/**')
    return out + [f'{audit.folder()}/**'] + list(C.run['findings'] or [])


def findings_where() -> str:
    """Where a research task's findings go (F36), for its brief."""
    return ', '.join(f'`{g}`' for g in findings_globs())


class _Keep(dict):
    def __missing__(self, k: str) -> str:
        return '{' + k + '}'


# F156: what an agent asks of a person, in short steps: <notes>/asks/<ID>.json, read by need_detail (F162)
ASKS_PROMPT = """\
What you ask of a person (a CONFIRM, DECIDE or BLOCKED, or `ask`) is read in Needs you, often on a phone. The line is \
one short sentence, at most about 100 characters. It starts with what the person does, in words a person who never saw \
the task understands, and the reason comes second; it names no task id without that task's title. \
A wait on a task or a release is `--after <ID>`, and a wait a check can read is `--until <CHECK>` (`release:X.Y.Z` for this project's own release, `version:X.Y.Z` for \
agent-runner's, `login:PROVIDER`, `tool:NAME`, `check:NAME`, or `date:YYYY-MM-DD` when all it waits for is a day, and it reopens by \
itself then): never `BLOCKED:`, as no person is needed. When this machine can see a `BLOCKED:` or `CONFIRM:` ask \
was done (a login, a tool, a version, a check), add `--recheck <CHECK>` (the same checks as `--until`; a `DECIDE:` \
takes none): the card stays under Needs you, and the run reopens the task by itself once the checks pass. \
`done --blocked` refuses a \
CONFIRM or BLOCKED line over 200 characters with no ask file, or one that waits on an open task or release with no \
`--after`. When there is more to say, write it first to the ask file {path}, as \
JSON: {{"summary": <what is wanted, one sentence>, "where": <the device or place>, "steps": [<what to do>, …], \
"expect": [<what they should see>, …], "shots": [{{"file": <a picture's or video's path>, "caption": <what it shows>}}]}}; shots takes pictures and .mp4 \
or .webm videos, under {shots}/, 50 MB each, and anything to watch or look at is attached there or given as a link, \
never as an address to type or a hand-written /concept/ page (`done --blocked` refuses a /concept/<ID> of a task with \
no concept filed); leave out \
what you do not need. One action per step, in words the person sees on screen, no file names or code (a failed command and its error, \
when too long for the line, go in the commit message). For a check or choice about looks, take small screenshots, put under {shots}/, with no secrets or \
tokens in them. The file is optional; write a new one for each ask.

A `DECIDE:` is one question: two choices crossed in one bracket are two (ask the next once this one is answered). It may be read days later by someone who has not seen the chat: name the project, the thing and the problem in plain words, never "this", "it", "like this" or "What should I do?". Short answers become buttons: end the question with them in a bracket, as in `DECIDE: Should tasks added after an automatic release is queued go in the next release, instead of holding it up? [Yes (recommended) / No]`, before any link (about a page, always its link), or as "options": [{{"name": "Full", "rec": true}}, {{"name": "Small"}}] in the ask file. With `ask` use the ask file: a bracket there gives no buttons. Every DECIDE and every `ask` needs 2 to 4 options, exactly one recommended, or it is refused; only a question whose answer must be the person's own words (a name, a value) goes without, with `--own-words`. Give only the real choices (no 'Not now', none restating another), each under 80 characters and no ` / ` in one, the recommended first; a trade-off's options get "plus", "minus" (and the recommended a "why") in the ask file. The headline is plain words, under 120 characters, no code words: those go in the ask file's "details". Good: `DECIDE: Should agent-runner keep finished task branches for a week? [Keep a week (recommended) / Delete at once]`; bad: `DECIDE: Prune task/* refs in gitops.py? [Yes / No / Not now]`. Each says what happens and is clear without the chat: never a bare task id (say what it is, the id in brackets at most).

When you block with `BLOCKED:` because of steps only a person can take (a login, a certificate or signing key, \
a secret, a click in a third-party dashboard), write the steps, links, commands and inputs they have to do in that \
file: a step is words or {{"text", "link", "cmd", "on"}}, and "inputs" lists what they give back (a secret is only \
named there; the person's answer carries its value). Here a step may hold a link or a command. Write only steps you cannot do yourself, checked \
and not guessed, and put no secret in the file. Never tell the person to run a script. When they answer, the \
reopening note gives you their values, and a secret is in {env} as NAME='value'. A Login's 2FA code is no such \
block: `{cmd} login code NAME "why"` asks for it under Needs you and waits, then prints it once. A Login you need that \
does not exist: the same command prints the block line, whose link opens the Login form with its name and purpose \
filled in; never send the person to the Tools page for a secret it has no field for. An API key or token saved as a \
Login on the Tools page (a name only, never its value) is used as `{cmd} login use NAME --env VAR -- CMD` (e.g. \
`--env CLOUDFLARE_API_TOKEN`); `{cmd} login list` names the saved ones."""


REVIEW_PROMPT = """\
Spec review, before `done` (after mattpocock/skills code-review, MIT; its Spec axis only): commit your work, \
then give a fresh subagent ({who}; with none, a fresh one-shot session of your agent CLI) only the \
output of `git diff {base}...HEAD` and of `{runner} plan brief {tid}`, nothing of this conversation, and ask it \
for, in under 300 words, each finding quoting the task's words: (a) what the task asked for that is missing or \
partial, (b) what the diff does that was not asked, (c) what looks implemented but wrong. Fix (a) and (c) on \
this branch before `done`, never file them: filing would land known-broken work. Revert (b) from this branch; \
if the extra is worth keeping, file it as a follow-up (`{runner} plan add <KIND> "<what the review found>" \
--files … --pri normal`), and file the same way anything broken outside this task's files or already broken \
before it. Skip the review when the diff is under {min_lines} changed lines (`git diff --shortstat \
{base}...HEAD`, insertions plus deletions) and the task has no long-form brief (plan/tasks/{tid}.md); {long}. \
Say how it ended with `done`'s flag: `--review nothing`, `--review "fixed:<what>"`, `--review filed:<IDs>` \
(with what was fixed too, if any: `--review "fixed:<what>;filed:<IDs>"`) or `--review skipped` (small); `done` \
refuses without it."""


ONCE_REVIEW = """\
Spec review, before `done` (after mattpocock/skills code-review, MIT; its Spec axis only): commit your work, then \
run `{runner} review {tid} --base {base}`, with a command time limit of 1000 seconds (or in the background, waiting \
for it to end). It gives a fresh one-shot only the diff and the task's brief and prints its findings: (a) what the \
task asked for that is missing or partial, (b) what the diff does that was not asked, (c) what looks implemented but \
wrong. When it says the one-shot did not run, review your own work as a fresh reader would: read only `git diff \
{base}...HEAD` and `{runner} plan brief {tid}`, and list the same. """ + REVIEW_PROMPT[REVIEW_PROMPT.index('Fix (a)'):]


DOCS_PROMPT = """\
Hand CHANGELOG, docs, README, journal and plan-text edits (a `plan add` or `plan note` text) to the `docs` \
subagent (the Agent tool, subagent_type "docs"): tell it the file or command, what to say and why, and the \
facts it needs. Then check its result (`git diff`, `{runner} plan {tid}`) and fix what it got wrong yourself."""

# F451: what a session reads stays in its context and is paid for again every turn
READS_PROMPT = """\
Read only the ranges you need: find the place first (`grep -n`, or the file's outline in the brief), then read that \
range. Do not read a big file whole, or read again a range you already have and that has not changed. Read all the \
task needs."""

SEARCH_PROMPT = """\
Hand a broad search over several files to a read-only search subagent (the Agent tool, `Explore`) that returns \
file:line and a short conclusion; look up a known place yourself."""

SUBAGENTS = {
    'review': ('A fresh spec reviewer for the review before done: give it only the diff and the task brief, '
               'never the conversation, and it lists what is missing, what was not asked and what looks wrong.',
               'You review a diff against the task brief you are handed, nothing else: you have none of the '
               'conversation that wrote it. Read the diff and the brief (open a changed file in the repo only to '
               'check a finding), then answer as the message asks, each finding quoting the task\'s words. Change '
               'no file.'),
    'docs': ('Writes documentation and plan text: CHANGELOG, docs, README, journal edits and the text of a '
             '`plan add` or `plan note`. Tell it the file or command, what to say and why.',
             'You make the documentation or plan-text change you are asked for, and only that: in the repo\'s own '
             'style and with the terms of its GLOSSARY.md, if it has one. Change no code and commit nothing. '
             'Answer with what you changed: each file or command, and a line on what it says now.'),
}


def subagents() -> dict:
    """F101: the task session's Claude Code subagents (`--agents`), each on its `[models]` role: `review` when
    the spec review is on, `docs` unless `[models] docs = false`. F406e: none on another provider's model: that
    review is `run review`, and those docs are the task's own."""
    try:
        models = C.raw.get('models') or {}
    except (AttributeError, KeyError, TypeError):  # no config loaded
        return {}
    on = {'review': review_on(), 'docs': True}
    return {role: {'description': desc, 'prompt': prompt, 'model': models[role]}
            for role, (desc, prompt) in SUBAGENTS.items() if on[role] and models.get(role) and not harness_session(models[role])}


def agent_tool() -> bool:
    """F451: a Claude Code task session has the Agent tool: every one that is not lean, else as `slots.lean` gives it."""
    try:
        return not C.run['lean'] or review_on() or bool(subagents())
    except (AttributeError, KeyError, TypeError):  # no config loaded
        return False


def review_on() -> bool:
    """F28: `[run] review` (default on): the slot prompt asks for a spec review before done."""
    try:
        return C.run.get('review', True) is not False
    except AttributeError:  # no config loaded
        return False


def harness_session(model: str) -> bool:
    """F132: a session on `model` runs in the harness loop (another provider's than claude): no Agent tool."""
    if not model:
        return False
    try:
        from agent_runner.config import harness_model
        return harness_model(model, C.providers)
    except AttributeError:  # no config loaded
        return False


def review_prompt(tid: str, cwd: Path, harness: bool = False) -> str:
    """REVIEW_PROMPT filled in: the branch the diff is taken against, the skip threshold, and whether this task
    has a long form (then it is reviewed whatever its size). F406e: with `harness` (a harness loop session, which
    has no subagents), or a [models] review of another provider, it is a one-shot: ONCE_REVIEW."""
    try:
        base = default_branch()
    except SystemExit:
        base = 'main'
    try:
        plan_dir = C.plan_dir if C.plan_external else cwd / os.path.relpath(C.plan_dir, C.root)
        has_long = P.long_form(plan_dir, tid).exists()
    except (OSError, ValueError):
        has_long = False
    if harness or harness_session((C.raw.get('models') or {}).get('review') or ''):
        return ONCE_REVIEW.format(
            base=base, runner=C.command, tid=tid, min_lines=int(C.run.get('review_min_lines', 50)),
            long='this task has one, so review it whatever its size' if has_long else 'this task has none')
    return REVIEW_PROMPT.format(
        who='the Agent tool, subagent_type "review"' if 'review' in subagents() else 'the Agent tool',
        base=base, runner=C.command, tid=tid, min_lines=int(C.run.get('review_min_lines', 50)),
        long='this task has one, so review it whatever its size' if has_long else 'this task has none')


# --- F18: pick sheets for a DECIDE with more than one question (agent_runner/sheet.py) ---------------------------------------
#
# An agent that blocks with `DECIDE:` on a choice writes it as questions with answers to <notes>/sheets/<ID>.json,
# has the runner publish its page with `agent-runner sheet <ID> --publish` (F411) and blocks with
# `DECIDE: <summary> <the sheet's url>`. Needs you, the feed and the control brief show one line, '<summary>.
# Pick on the sheet or reply go', and the link. The sheet's Send gives a reply line (`<ID> picks: a=b …`) that
# the session the person talks to passes to `sheet <ID> --picks`; 'go' is `sheet <ID> --go`. Both reopen the
# task (`plan confirm`) with each answer spelled out in its note. `[run] questionnaires = false` turns it off.

SHEET_PROMPT = """\
When you block with `DECIDE:` on a choice that takes more than one question (a pick-list, settings), or whose answers each need a why (a sheet is the one `DECIDE:` that holds several), write the choice \
as a pick sheet, not as a numbered list: no option numbers anywhere. Write {path} as JSON: "title" (a short \
name), "summary" (one line that says what is ready), "intro" \
(one or two sentences), and "groups": [{{"heading": <a kind of change>, "questions": [{{"id": <short key>, \
"q": <a plain question>, "answers": [<2-3 short answers>], "recommended": <index of your pick>, "keep": \
<index of the answer that changes nothing; leave it out when every answer changes something>, "why": <one or two lines>}}]}}]; `backticks` show as \
code. Check it with `{runner} sheet {tid}` and publish it with `{runner} sheet {tid} --publish`: it prints the sheet's URL \
(its Send writes the picks there; with no URL, the run page has the sheet: leave the link out). Give it up to 6 minutes. Then block with `--blocked "DECIDE: <the summary> <the sheet's url>"`. Their picks (or 'go' for your recommendations) reopen {tid} with each \
answer in its note."""


def questionnaires_on() -> bool:
    """F18: `[run] questionnaires` (default on): a DECIDE with more than one question is asked as a pick sheet."""
    try:
        return C.run.get('questionnaires', True) is not False
    except (AttributeError, NameError):  # no config loaded
        return False


def has_sheet(tid: str) -> bool:
    """Has `tid` a pick sheet (<notes>/sheets/<tid>.json), with questionnaires on."""
    if not questionnaires_on():
        return False
    try:
        return C.notes('sheets', f'{tid}.json').is_file()
    except (OSError, SystemExit, AttributeError, NameError):
        return False


def concept_at(cwd: Path | None) -> bool:
    """C48: is the worktree `cwd` on a concept task's branch (`task/<ID>`): the one session that gets the Artifact tool."""
    if cwd is None:
        return False
    try:
        head = (git('rev-parse', '--abbrev-ref', 'HEAD', cwd=cwd).stdout or '').strip()
    except Exception:
        return False
    return head.startswith('task/') and plan_concepts.concept(head[5:])


def combined_brief(tid: str, mates: list[tuple], cwd: Path) -> str:
    """F531: what a combined session is told after lead `tid`'s brief: each partner's brief, and how each is done."""
    from agent_runner.combine import brief_text
    return brief_text(tid, mates, {t[0]: brief_for(t[0], cwd) for t in mates}, C.command) if mates else ''
