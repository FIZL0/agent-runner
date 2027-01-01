"""F166: what the run app's Settings view says of each setting: its name, its description (what it does, then what
changes when it is moved), its group, its home (the place a change is saved) and the parent it appears with.

Every key in `config.DEFAULTS` has a line here; `tests/test_settings.py` checks it. The notes beside DEFAULTS stay the
reference (`agent-runner settings`); these are the words for the person who decides.
"""
from __future__ import annotations

DEVICE, EVERYONE = 'device', 'everyone'  # a home: saved in runner.local.toml at once, or in runner.toml, committed at once

# (group, heading, where it is drawn, what the heading says of its home): 'page' on the page itself, 'advanced' behind
# Advanced, 'file' behind Project file (F448b: edited there too)
# F681 (concept K43, option A with B's Basics card): grouped by what a setting changes, in the order a person looks
# for it; Upkeep is behind its fold ('advanced'). WORDS' own first field is the group a key had before; `_GROUP_OF`
# places it now, and `home` keeps where it saved before (`_OLD_HOME`)
GROUPS: tuple[tuple[str, str, str, str], ...] = (
    ('basics', 'Basics', 'page', EVERYONE),
    ('pace', 'Pace and cost', 'page', DEVICE),
    ('checks', 'Checks', 'page', EVERYONE),
    ('shipping', 'Shipping', 'page', EVERYONE),
    ('models', 'Models', 'page', EVERYONE),
    ('chats', 'Chats', 'page', DEVICE),
    ('inbox', 'Inbox', 'page', EVERYONE),
    ('look', 'This device', 'page', DEVICE),
    ('upkeep', 'Upkeep', 'advanced', EVERYONE),
    ('commands', 'Commands', 'file', EVERYONE),
    ('files', 'Files and folders', 'file', EVERYONE),
    ('patterns', 'Patterns', 'file', EVERYONE),
    ('rules', 'Rules and the plan', 'file', EVERYONE),
)
_WHERE = {g: where for g, _, where, _ in GROUPS}
_HOME = {g: home for g, _, _, home in GROUPS}
# the homes of the groups WORDS names (before F681): a key saves where it did
_OLD_HOME = {'speed': DEVICE, 'landing': EVERYONE, 'models': EVERYONE, 'chats': DEVICE, 'machine': DEVICE, 'look': DEVICE,
             'merge': EVERYONE, 'work': EVERYONE, 'roles': EVERYONE, 'commands': EVERYONE, 'files': EVERYONE,
             'patterns': EVERYONE, 'rules': EVERYONE}
# F681: the group a key is drawn in, in page order; a key not named stays in its WORDS group (the Project file's)
_GROUP_OF: dict[str, str] = {k: g for g, ks in (
    ('basics', 'run.slots run.approve run.review models.control'),
    ('pace', 'run.usage_limits run.weekly_max run.session_max run.task_tokens run.task_usd run.task_size run.combine_tasks run.stack_max'),
    ('checks', 'run.mode run.by_hand_max run.review_min_lines models.review run.full_every_hours run.merge_test run.full_gate_every'),
    ('shipping', 'run.approve_wait run.approve_batch run.approve_diff_lines git.push_merge git.no_push git.pr git.pr_reviewer '
                 'git.pr_queue git.pr_max run.releases run.auto_release git.land_edited git.master_branch'),
    ('models', 'models.provider models.sizes models.code models.fix models.order models.move_on models.fallback models.docs models.feed '
               'models.tiers models.local run.acp run.acp_claude'),
    ('chats', 'run.remote run.remote_slots run.silent run.control run.control_idle ui.chat_quiet run.grill '
              'run.questionnaires run.voice_learn'),
    ('inbox', 'run.ci_watch run.issues_watch run.issues_trust run.issues_reply run.followups run.linear_watch run.todo_watch run.todo_watch_trust run.needs_order run.needs_digest run.decide_default_after'),
    ('look', 'run.web run.web_port run.web_open run.web_https ui.trusted_networks devices.off_limits ui.theme run.auto_upgrade run.install_skill '
             'run.agent run.engine'),
    ('upkeep', 'run.slot_max_gb run.min_free_gb run.main_clean run.proc_max_gb run.min_free_mem_gb run.sparse run.sparse_always '
               'run.batch_max run.max_unmerged run.fix_merges run.fix_ahead_max run.repair_merges run.retries run.command_timeout run.hooks_timeout '
               'run.idle_timeout run.gate_timeout run.fix_timeout run.stall run.gates_max run.stack_max run.test_runs '
               'run.split_files run.auto_audit models.audit run.audit_tokens run.audit_lenses run.spare_limit run.spare_brief run.context_warn run.lean '
               'run.slot_memory run.slot_memory_share run.pressure_limit plan.lessons run.include_task_id_in_commit run.rules_pointer plan.need_files plan.context_kb '
               'models.kinds'),  # the kinds' rows pick it in Models; its whole table is here
) for k in ks.split()}
# F681: the hint on a row, at most 6 words; the description shows once the row is open. A key not named shows its description
HINTS: dict[str, str] = {
    'run.slots': 'More is faster, uses more',
    'run.approve': 'Nothing pushed until you OK',
    'run.review': 'A second agent checks it',
    'models.control': 'Stronger answers, uses more',
    'run.usage_limits': 'Read and show your usage',
    'run.weekly_max': 'New tasks wait above it',
    'run.stack_max': 'Lower: one red entry fails fewer',
    'run.session_max': 'New tasks wait above it',
    'run.task_tokens': 'Stops a runaway task',
    'run.task_usd': 'Stops a costly task',
    'run.task_size': 'Big tasks split into parts',
    'run.combine_tasks': 'One session per busy file',
    'run.mode': 'Rapid, careful or production',
    'run.review_min_lines': 'Small changes go unreviewed',
    'models.review': 'A cheaper one finds less',
    'run.merge_test': 'Test every merge',
    'run.full_every_hours': 'After quick tests, test everything',
    'run.full_gate_every': 'Other merges test only changes',
    'run.approve_wait': 'Groups related work together',
    'run.approve_batch': 'Ask sooner at this many',
    'run.approve_diff_lines': 'Diff shown on Review',
    'git.push_merge': 'Push after each good merge',
    'git.no_push': 'Nothing ever leaves this machine',
    'git.pr': 'You merge on GitHub',
    'git.pr_reviewer': 'Who reviews each pull request',
    'git.pr_queue': "Use GitHub's merge queue",
    'git.pr_max': 'Tasks wait at this many',
    'run.releases': 'Show and queue releases',
    'run.auto_release': 'Queue releases by themselves',
    'git.land_edited': 'When your edits block landing',
    'git.master_branch': 'Where finished work lands',
    'models.provider': 'Where your models run',
    'models.sizes': 'By simple or complex',
    'models.code': 'Tasks of no other kind',
    'models.fix': 'Fixes conflicts and merges',
    'models.fallback': 'Models used at a limit',
    'models.order': 'Logins in order of use',
    'models.move_on': 'Next login, or wait',
    'models.docs': 'Writes docs and changelog lines',
    'models.feed': 'Publishes the page copy',
    'models.tiers': 'Names on other providers',
    'models.local': 'Models on your own network',
    'run.acp': 'Copilot through ACP',
    'run.acp_claude': 'Claude through ACP',
    'run.remote': 'Chats in the Claude apps',
    'run.remote_slots': 'Slots in the Claude apps',
    'run.silent': 'Only the first alert',
    'run.control': 'Bring cut-off chats back',
    'run.control_idle': 'Closed, words kept',
    'ui.chat_quiet': 'Moves down in Chats',
    'run.grill': 'Rounds of questions first',
    'run.questionnaires': 'Choices as a page',
    'run.voice_learn': 'Offer wording rules to keep',
    'run.ci_watch': 'Failed checks become bugs',
    'run.issues_watch': 'New issues become tasks',
    'run.issues_trust': 'Check first or do',
    'run.issues_reply': 'Post or ask first',
    'run.followups': 'Start small follow-ups or hold',
    'run.linear_watch': 'Linear issues become tasks',
    'run.todo_watch': 'TODO comments become tasks',
    'run.todo_watch_trust': 'How a comment is taken',
    'run.needs_order': 'What Needs you shows first',
    'run.needs_digest': 'Daily Needs you digest from',
    'run.decide_default_after': 'Take my recommended answer after',
    'run.web': 'Serve this page',
    'run.web_port': 'The page’s port',
    'run.web_open': 'Who can reach the page',
    'run.web_https': 'An https address',
    'ui.trusted_networks': 'Where no key is needed',
    'devices.off_limits': 'Machines agents never reach',
    'ui.theme': 'Light or dark terminal',
    'run.auto_upgrade': 'Install new versions, restart',
    'run.install_skill': 'Your sessions know the run',
    'run.agent': 'The Claude Code program',
    'run.engine': 'Terminal or stream',
    'run.slot_max_gb': 'Bigger loses old builds',
    'run.min_free_gb': 'Below it, clean and wait',
    'run.main_clean': 'Daily clean-up of the main checkout',
    'run.proc_max_gb': 'Bigger processes are ended',
    'run.min_free_mem_gb': 'Below it, end the biggest',
    'run.sparse': 'Only the named folders',
    'run.sparse_always': 'Folders every worktree holds',
    'run.batch_max': 'Merged and tested together',
    'run.max_unmerged': 'Slots wait past this many',
    'run.fix_merges': 'A session fixes conflicts',
    'run.fix_ahead_max': 'Fixed beside other merges',
    'run.repair_merges': 'One repair try per merge',
    'run.retries': 'Tries after unsaved work',
    'run.by_hand_max': 'Longer by-hand list: triaged',
    'run.command_timeout': 'Then a command has failed',
    'run.hooks_timeout': 'Then a hook has failed',
    'run.idle_timeout': 'No output, no work: stopped',
    'run.gate_timeout': 'Backstop for slow tests',
    'run.fix_timeout': 'Backstop for fix sessions',
    'run.stall': 'Quiet session counts as stalled',
    'run.gates_max': 'Merges tested side by side',
    'run.stack_max': 'Merges stacked at once',
    'run.test_runs': 'Test runs side by side',
    'run.split_files': 'Split files tasks wait on',
    'run.auto_audit': 'Look for what is stale',
    'models.audit': 'A cheaper one finds less',
    'run.audit_tokens': 'Stops a long audit',
    'run.spare_limit': 'Use usage that would expire',
    'run.spare_brief': 'Proposal, or audit filing tasks',
    'run.audit_lenses': 'What else an audit checks',
    'run.context_warn': 'Tell big sessions to finish',
    'run.lean': 'Only the tools a task needs',
    'run.slot_memory': "Keep Claude Code's memories",
    'run.slot_memory_share': 'A memory hog stops alone',
    'run.pressure_limit': 'A busy machine starts no more',
    'plan.lessons': 'Notes for the next task',
    'run.include_task_id_in_commit': 'Commit titles start with it',
    'run.rules_pointer': 'One line to the guide',
    'plan.need_files': 'Refuse tasks without files',
    'plan.context_kb': 'Warn past this size',
    'models.kinds': 'The whole table by kind',
}

# '<table>.<key>': (group, name, description); in the order the page draws them
WORDS: dict[str, tuple[str, str, str]] = {
    # on the page
    'run.slots': ('speed', 'Tasks at once', 'How many tasks are worked on together. More finishes sooner and uses your limit faster.'),
    'run.usage_limits': ('speed', 'Usage limits', 'Hold new tasks at the 5-hour and weekly limits below. Off: usage is never read or shown.'),
    'run.stack_max': ('speed', 'Merge stack depth', 'How many finished tasks are tested together before landing. 0 follows the number of tests run at once.'),
    'run.weekly_max': ('speed', 'Weekly limit', 'New tasks wait once your 7-day Claude usage passes this. Running tasks finish.'),
    'run.session_max': ('speed', '5-hour limit', 'New tasks wait once your 5-hour Claude usage passes this. Running tasks finish.'),
    'git.master_branch': ('landing', 'Working branch', 'The branch finished work is applied to; tasks start from it. Empty: found by itself.'),
    'run.approve': ('landing', 'Ask me before publishing', 'Finished work waits in Needs you until you approve it. Off: it is pushed once its tests pass.'),
    'run.approve_wait': ('landing', 'Wait before asking', 'Minutes with no new related change before you are asked. Longer groups more work into one question.'),
    'run.approve_batch': ('landing', 'Ask at once at', 'This many related changes are put to you at once, without the wait. Lower asks sooner.'),
    'run.approve_diff_lines': ('merge', 'Diff lines shown', 'How many lines of each change\'s diff its Review page shows before it is cut. 0: no diff.'),
    'run.review': ('landing', 'Review each task', 'A second agent checks the work against what you asked. Off: faster, but nothing catches what was missed.'),
    'run.releases': ('landing', 'Manage releases', 'Releases are shown, and you can queue one. Off: nothing about releases shows, and none is queued by itself.'),
    'run.auto_release': ('landing', 'Release by itself', 'A release is queued every so many tasks, when the run goes idle, or both. Both off: you ask for each one.'),
    'git.land_edited': ('landing', 'My unsaved edits are in the way', 'Wait: finished work waits for you. Set aside: your edits move to a branch so it can land.'),
    'run.ci_watch': ('landing', 'Fix failed GitHub checks', 'A check that fails on GitHub is filed as an urgent bug. Off: nobody looks.'),
    'run.issues_watch': ('landing', 'Take GitHub issues', 'Each new open issue becomes a task. Off: issues stay on GitHub.'),
    'run.todo_watch': ('work', 'Take TODO comments', 'Each new TODO(agent): comment in the code becomes a task. Off: comments stay in the code.'),
    'run.todo_watch_trust': ('work', 'Trust TODO comments', 'How a TODO comment is taken: trust does it as written, skeptical checks it first, approve waits for your approval first.'),
    'run.linear_watch': ('work', 'Take Linear issues', 'Each new open issue of this Linear team becomes a task, answered when it lands. Off: issues stay in Linear.'),
    'run.followups': ('landing', 'Small follow-ups', 'Auto: small follow-ups agents file start by themselves. Ask: they wait in one list for you.'),
    'run.issues_reply': ('landing', 'Answer issues by itself', 'Auto: when a task closes, its issue gets a comment at once. Ask: you see the comment first and approve, change or skip it.'),
    'run.issues_trust': ('landing', 'Trust what an issue says', 'Check first: the agent confirms it in the code. Do as written: it is done as asked and the issue closed.'),
    'models.provider': ('models', 'Provider', "Where your models run. Opus, sonnet and haiku become its matching models. A model set as provider:model keeps its own."),
    'models.control': ('models', 'Chat model', 'The model your chats run on. A stronger one answers better and uses more of your limit.'),
    'models.review': ('models', 'Reviews', 'The model that reviews each task. A cheaper one finds less.'),
    'run.acp': ('models', 'Copilot through ACP', 'On: Copilot tasks run in Copilot\'s own agent, on your plan login. Off: in the built-in loop.'),
    'run.acp_claude': ('models', 'Claude through ACP', 'On: Claude tasks run in Claude\'s ACP agent, on your plan login only. Off: in Claude Code.'),
    'run.remote': ('chats', 'Steer from the Claude apps', 'Your chats show in the Claude apps on your phone. Auto: on when it can work.'),
    'run.remote_slots': ('chats', 'Slots in the Claude apps', 'When I open one: a slot is listed once you open it. Always: every slot has its own entry.'),
    'run.silent': ('chats', 'No phone alerts', 'Chats stop sending alerts to your phone after their first one. Off: Claude alerts you as usual.'),
    'run.control': ('chats', 'Reopen chats', 'A run brings back chats a shutdown cut off and lets the Claude apps start chats. Off: neither.'),
    'run.control_idle': ('chats', 'Close quiet chats after', 'A chat with nothing said in it this long is closed. Its words are kept.'),
    'ui.chat_quiet': ('chats', 'Gray out a chat after', 'A chat that needs no reply moves to the bottom of Chats after this long. Off: it keeps its place.'),
    'run.grill': ('chats', 'Questions before a task', 'When I ask: a chat asks you rounds of questions only then. Also big asks: for big vague ones too. Off: never.'),
    'run.questionnaires': ('chats', 'Ask choices on a page', 'A choice is put to you as a page with answers to pick. Off: as a list in text.'),
    'run.voice_learn': ('chats', 'Learn how I word things', 'A chat that had to say something again offers a wording rule to keep. Off: rules are added only when you ask.'),
    'run.needs_order': ('chats', 'Order of Needs you', 'What you see first in Needs you: the oldest, the newest, or the order of the plan.'),
    'run.needs_digest': ('chats', 'Daily digest from', 'From this hour each day, one line says what waits on you, with one tap to take every recommended answer. Off: none.'),
    # advanced
    'run.slot_max_gb': ('machine', 'Biggest worktree', 'A worktree larger than this loses its oldest build output before its next task. 0: never.'),
    'run.min_free_gb': ('machine', 'Minimum free disk', 'Below this, free worktrees are cleaned and new tasks wait. 0: never.'),
    'run.sparse': ('machine', 'Sparse worktrees', "For huge repos: each task's worktree holds only the folders of the files it names."),
    'run.sparse_always': ('machine', 'Folders every worktree holds', 'With sparse worktrees on: these folders are in every worktree too.'),
    'run.main_clean': ('machine', 'Daily main clean-up', 'A command that cleans the main checkout daily and when the disk is low. Auto: the project\'s own, if any. Off: never.'),
    'run.proc_max_gb': ('machine', 'Biggest process', 'A process of the run using more memory than this is ended. Auto: a quarter of the memory. 0: never.'),
    'run.min_free_mem_gb': ('machine', 'Minimum free memory', "Below this, the run's biggest process is ended. 0: never."),
    'run.web': ('look', 'Run page', 'The run serves this page on your network. Off: no page, only the terminal.'),
    'run.web_port': ('look', 'Run page port', 'The port this page is on. With Runner Home, setting one keeps it open beside Home.'),
    'run.web_open': ('look', 'Run page opens on', 'Everywhere: your other devices open this page too. Here: only this computer, by its localhost link. Applies from the next run.'),
    'run.web_https': ('look', 'Run page over https', 'An https address for this page on your tailnet, by Tailscale Serve on the next port. Talk needs https for the mic.'),
    'ui.trusted_networks': ('look', 'Networks with no key', 'No key needed from, one per line: all (no key anywhere), tailnet, a CIDR, or a host name. Empty: key needed.'),
    'devices.off_limits': ('look', 'Off-limits devices', 'Machines no agent may reach, one per line: a name, ssh alias or Tailscale name. Their checks wait for you.'),
    'ui.theme': ('look', 'Terminal colors', 'The colors of the terminal page and of a session on this page. Light suits a bright terminal.'),
    'run.auto_upgrade': ('look', 'Update by itself', 'A newer agent-runner is installed, and the run restarts on new code, between merges. Off: only when you press upgrade or restart.'),
    'run.install_skill': ('look', 'Guide for your own sessions', 'Keeps the agent-runner guide where sessions you start find it. Off: they do not know the run.'),
    'run.agent': ('look', 'Claude Code program', 'The program that runs a session: one found on this machine, or another path for a wrapper around Claude Code.'),
    'run.engine': ('look', 'How a slot runs', 'Terminal: a session you can attach to. Stream: no terminal and no Claude apps.'),
    'run.batch_max': ('merge', 'Merge together at most', 'Finished tasks tested as one group, at most this many. 1: one at a time. 0: no limit.'),
    'run.max_unmerged': ('merge', 'Slow down past', 'With more finished tasks than this waiting to merge, slots are left free. 0: never.'),
    'run.merge_test': ('merge', 'Test on merge', 'Run the tests on every merge. Rapid mode turns this off.'),
    'run.full_every_hours': ('merge', 'Whole test every', 'Hours after which the whole test runs again, when a shorter one is used. 0: never.'),
    'run.full_gate_every': ('merge', 'Whole test every N merges', 'One merge in this many runs the whole test; the others only the tests the change picks. 0: the whole test every time.'),
    'run.fix_merges': ('merge', 'Fix merge conflicts', 'A session resolves a conflict. Off: it waits for you.'),
    'run.fix_ahead_max': ('merge', 'Conflicts fixed at once', 'How many are fixed beside other merges. 0: one at a time, while merges wait.'),
    'run.retries': ('merge', 'Start again after leftover work', 'Times a task whose session left work uncommitted starts again from it. 0: it asks you at once.'),
    'run.by_hand_max': ('work', 'Most checks to try by hand', 'Past this many checks to try by hand, one task is queued to shorten the list instead. 0: no limit.'),
    'run.repair_merges': ('merge', 'Repair failed merges', 'A merge that fails its test gets one session to repair it. Off: it goes back at once.'),
    'run.command_timeout': ('merge', 'Longest command', 'Seconds a test or command may take before it counts as failed. Too low fails slow tests.'),
    'run.hooks_timeout': ('merge', 'Longest project hook', 'Seconds a command under When the run goes idle or After each landing may run before it is stopped. 0: no limit.'),
    'run.idle_timeout': ('merge', 'Stop a hung test after', 'Seconds a merge test or fix session may go with no output and no work before it is stopped. 0: never.'),
    'run.gate_timeout': ('merge', 'Longest merge test', 'Seconds a merge test may run in all, even while busy. Too low fails slow tests.'),
    'run.fix_timeout': ('merge', 'Longest fix session', 'Seconds a session fixing a merge may run in all, even while busy. Then it gives up.'),
    'run.stall': ('merge', 'Stalled session after', 'Seconds a task session may sit quiet with no work before it counts as stalled. Then it is ended and its task blocked.'),
    'run.stack_max': ('merge', 'Stack depth', 'How many merges are stacked and tested at once. 0: as many as gates at once.'),
    'run.gates_max': ('merge', 'Gates at once', 'How many merges are tested side by side, each in its own kept worktree. 0: half the cores.'),
    'run.stack_max': ('merge', 'Stack depth', 'How many queued merges are tested stacked at once. Fewer: a failing one holds back less. 0: gates at once.'),
    'run.test_runs': ('merge', 'Test runs at once', 'How many merge test runs go at once. 0: a quarter of the cores, fewer under load.'),
    'git.no_push': ('merge', 'Never push', 'Nothing is pushed, and sessions are refused git push everywhere. Applies from the next run.'),
    'git.pr': ('merge', 'Pull requests', 'Each finished task is a pull request you merge on GitHub; the run merges nothing. Applies from the next run.'),
    'git.pr_reviewer': ('merge', 'Reviewer', 'The GitHub login asked to review each pull request. Empty: nobody.'),
    'git.pr_queue': ('merge', 'Merge queue', 'An approved pull request with green checks goes in GitHub\'s merge queue. Off: a person merges it.'),
    'git.pr_max': ('merge', 'Open pull requests', 'No new task starts while this many pull requests are open. 0: no limit.'),
    'git.push_merge': ('merge', 'Push each merge', 'The shared branch is pushed after each merge that passed. Off: you push.'),
    'run.mode': ('work', 'Mode', 'Rapid: less review. Careful: the defaults. Production: all reviewed, full tests, you approve. Your own settings win.'),
    'run.review_min_lines': ('work', 'Smallest change to review', 'A change with fewer lines than this skips the review. Lower reviews more.'),
    'run.split_files': ('work', 'Split busy files', 'When slots stand free because 3 tasks wait for one file, a task to split that file is queued. Off: they wait.'),
    'run.auto_audit': ('work', 'Audit by itself', 'When the run is idle and so many tasks have landed, one looks for what is stale, unused or wasted. Off: none.'),
    'models.audit': ('work', 'Audit model', 'The model that audits what changed, also in an audit you add. A cheaper one finds less.'),
    'run.audit_tokens': ('work', 'Token cap per audit', 'An audit that uses more tokens than this stops and keeps what it found. 0: no cap.'),
    'run.decide_default_after': ('work', 'Go with my recommendation after', 'Hours a question with a recommended answer waits before the run takes it; never for releases, money, secrets or logins. 0: never.'),
    'run.spare_limit': ('work', 'Use spare limit', 'Near the weekly reset (last 24 h): idle runs use leftover usage on one proposal. Now: any idle time. Off: none.'),
    'run.spare_brief': ('work', 'Spare work', 'What a spare task does. Deep: audits one area and files tasks the run builds.'),
    'run.audit_lenses': ('work', 'What an audit also looks for', 'Lenses: assumptions, bad calls, clashes, slop. Empty: the usual audit.'),
    'run.slot_memory': ('work', 'Slots keep memories', 'Slot sessions keep Claude Code\'s memories. Off: they start with none (after memories moved into lessons).'),
    'run.pressure_limit': ('work', 'Machine busy limit', 'No new task or gate starts while disk or memory pressure over all runs is past this % (last minute). 0: off.'),
    'run.slot_memory_share': ('work', 'Memory per slot', 'Share of memory one slot may use (0.5: half). Past it that task stops and resumes; twice, it waits for you. 0: no cap.'),
    'run.task_tokens': ('work', 'Token cap per task', 'A task that uses more tokens than this stops and is parked. 0: no cap.'),
    'run.task_usd': ('work', 'Dollar cap per task', 'A task that costs more than this at list price stops and is parked. 0: no cap.'),
    'run.context_warn': ('work', 'Warn about a full session', 'A session larger than this many thousand tokens is named in the log and told once to finish. Nothing stops. 0: never.'),
    'run.task_size': ('work', 'Split tasks bigger than', 'Counts code files, numbered outcomes and text. A bigger task is split into parts. 0: never.'),
    'run.combine_tasks': ('work', 'Combine tasks on one file', 'Small ready tasks that edit the same file run in one session, one after another. Off: each waits for its own.'),
    'run.lean': ('work', 'Lean sessions', 'Tasks get only the tools they need, without your plugins and settings. Off: they load everything and use more.'),
    'run.include_task_id_in_commit': ('work', 'Task id in commits', "Each commit's title starts with its task's id. Off: it does not."),
    'run.rules_pointer': ('work', 'Guide line in the rules file', 'A run adds one line to the rules file that points at its guide. Off: the file is left alone.'),
    'plan.need_files': ('work', 'Tasks must name files', 'A new task without files or a test is refused. Off: it is taken, but may clash with others.'),
    'plan.context_kb': ('work', 'Warn about long rules', 'Kilobytes of rules every session loads before the run warns you. 0: never.'),
    'plan.lessons': ('work', 'Lessons', "What agents learned about some files, shown to the next task on them. Off: none kept or shown."),
    'models.kinds': ('roles', 'Model for each kind', 'The model a task runs on, by the letter of its id. It wins over Other tasks.'),
    'models.sizes': ('roles', 'Model for each size', 'The model for a task marked simple or complex. It wins over its kind. Not set: that size is ignored.'),
    'models.code': ('roles', 'Other tasks', 'The model for a task whose kind has none. Every kind has one, so this rarely changes anything.'),
    'models.fix': ('roles', 'Conflict fixes', 'The model that resolves conflicts and repairs merges. A cheaper one fails more often.'),
    'models.docs': ('roles', 'Docs helper', 'The model that writes docs and changelog lines for a task. Off: the task writes them itself.'),
    'models.feed': ('roles', 'Run page copy', 'The model that publishes the run page copy on claude.ai. It is short work, so a cheap one does it.'),
    'models.order': ('roles', 'Provider order', 'Every provider with a login, in the order to use them. One with no login is skipped.'),
    'models.move_on': ('roles', 'At a limit, move to the next login', 'On: a task at its limit goes on with the next login in order. Off: it waits.'),
    'models.fallback': ('roles', 'When a limit is reached', 'Other models a task goes on with at a limit, in order. Empty: it waits for the reset.'),
    'models.local': ('roles', 'Allow local models', 'Lets a role name a model that runs on your own network. Off: such a name is refused.'),
    'models.tiers': ('roles', 'Opus, sonnet and haiku elsewhere', "The model each name means on another provider, like { copilot = { opus = \"claude-opus-5.5\" } }. Empty: the built-in ones."),
    # the project file, read only here
    'run.test': ('commands', 'Test command', 'Every task and merge must pass it. Empty: nothing is tested.'),
    'run.affected_tests': ('commands', 'Affected tests', 'What a task must pass before its commit, given the files it changed. A merge still runs the test command. Empty: off.'),
    'run.done_test': ('commands', 'Test before a commit', 'What a task must pass before its commit, in place of the test command. A merge still runs that. Empty: the test command.'),
    'run.test_since': ('commands', 'Quick test', 'Tests only what changed, at a merge. Empty: the whole test every time.'),
    'run.retest': ('commands', 'Test again', 'Runs only the tests that failed, to tell a real failure from load. Empty: a failure is taken as real.'),
    'run.build': ('commands', 'Build check', 'A quick build a conflict fix must pass before it is committed. Empty: only the whole test checks it.'),
    'run.docs_check': ('commands', 'Docs check', 'Runs in place of the test when only docs changed. Empty: nothing runs.'),
    'run.before_start': ('commands', 'Before a task', 'Must succeed before a task starts. The slot waits for it.'),
    'run.on_exit': ('commands', 'After a session', "Runs in the slot's folder when its session ends. Empty: nothing runs."),
    'hooks.idle': ('commands', 'When the run goes idle', 'Runs in the main checkout once new tasks have landed and nothing is left to do. Empty: nothing runs.'),
    'hooks.merge': ('commands', 'After each landing', 'Runs in the main checkout after a task lands. Empty: nothing runs.'),
    'run.slot_clean': ('commands', 'Clean a worktree', 'Runs in place of the built-in cleaning when disk is short. Empty: the built-in one runs.'),
    'run.command': ('commands', 'Runner command', 'What sessions type to reach the runner. Empty: this runner.'),
    'run.tools': ('commands', 'Shared tools', 'Things only one task can use at a time, like a test phone: how to check each, its web page and buttons. Empty: none.'),
    'run.checks': ('commands', 'Until checks', 'Commands that say whether what a blocked task waits on has come. Empty: none.'),
    'run.release_check': ('commands', 'Release check', 'A command that says whether a release task\'s release is out: exit 0 out, 75 not yet. Empty: GitHub.'),
    'run.join': ('commands', 'Join a file', 'Commands that join a conflict in a kind of file by themselves. Empty: a fix session does it.'),
    'plan.brief_extra': ('commands', 'Added to a brief', "A command whose output ends each task's brief. Empty: nothing is added."),
    'plan.outline': ('commands', 'File outline', "A command that lists a file's parts, shown in the brief. Empty: none is shown."),
    'run.home': ('files', "Runner's folder", "Where this project's worktrees and plan copy are kept. Moving it starts new worktrees there."),
    'run.notes': ('files', 'Log folder', "Where the run's logs are kept. Git ignores it."),
    'run.project': ('files', 'Project name', 'One of several runners on this repo: its own folders, working branch and landing worktree. Empty: the only runner.'),
    'run.linked_repos': ('files', 'Linked repos', 'Other repos whose branches named lane/NAME go with this one: when one lands here, you are asked to land the same branch there.'),
    'run.links': ('files', 'Linked files', 'Ignored files every worktree shares, such as big data. A worktree without its link misses those files.'),
    'run.copies': ('files', 'Copied files', 'Ignored files each new worktree gets its own copy of. A change in one worktree stays there.'),
    'run.slot_env': ('files', 'Slot variables', 'Extra environment variables each slot gets. Empty: only the slot number.'),
    'run.pass_env': ('files', 'Passed variables', "Names of the runner's own variables that slots also get. One not named here does not reach a slot."),
    'run.shared_files': ('files', 'Shared files', 'Files nearly every task changes. Two tasks may name one and still run together.'),
    'run.joinable': ('files', 'Files joined by line', 'Files with one record a line, where a conflict keeps both sides. Other files need a fix session.'),
    'git.push': ('files', 'Push to', 'Where finished work is pushed. Off: nothing is pushed.'),
    'plan.dir': ('files', 'Plan folder', 'Where the task list is kept. Outside the project, every checkout shares it.'),
    'plan.repo': ('files', 'Plan repository', 'A git repository of its own for the task list. Empty: it is in this one.'),
    'plan.journal': ('files', 'Journal folder', 'Notes kept per task and shown in its brief. Empty: none.'),
    'plan.journal_layout': ('files', 'Journal layout', 'How journal folders are named: by date, or by task id.'),
    'run.untested': ('patterns', 'Files tests cannot see', 'A merge that differs only in these is not tested again. Too wide lets untested changes land.'),
    'run.docs_files': ('patterns', 'Docs files', 'A change to only these skips the test. Too wide lets code skip it.'),
    'run.findings': ('patterns', 'Research files', 'The files a research task may change. A change to any other file is not merged.'),
    'run.failures': ('patterns', 'Failed test names', "Finds the failing tests' names in the test's output. Empty: a failure is not looked into."),
    'run.flaky': ('patterns', 'Flaky test names', 'Finds tests that passed only on a second try, to file them. Empty: none are filed.'),
    'run.suspect': ('patterns', 'Suspect block lines', 'Flags a block line that matches it in the log. Empty: none is flagged.'),
    'run.not_attempt': ('patterns', 'Not an attempt', "A first commit that matches does not count as the task's one try. Empty: every session counts."),
    'run.rules': ('rules', 'Rules file', "The project's rules every task is pointed at. Empty: none."),
    'run.prompt': ('rules', 'Task prompt', 'A file that replaces the built-in prompt. Empty: the built-in one.'),
    'run.prompt_extra': ('rules', 'Added to the prompt', 'A paragraph every task gets. Empty: nothing is added.'),
    'run.voice': ('rules', 'Wording file', 'Your rules for how sessions word things. Empty: the one in your home folder.'),
    'plan.glossary': ('rules', 'Glossary', "The project's words, named in every brief. Off: none."),
    'plan.setup_doc': ('rules', 'Setup doc', 'Where a task records an edit it made outside the repo, as a general recipe. Moved: done looks there.'),
    'plan.lookup': ('rules', 'Files to look things up in', 'More files the plan tool searches for a heading. Empty: only its own files.'),
    'plan.kinds': ('rules', 'Kinds of task', 'What each id letter means. Empty: the built-in list.'),
    'models.providers': ('rules', 'Model providers', 'Other services a model can come from. A key is never kept here, only its variable name.'),
}

# not its group's home
_HOMES: dict[str, str] = {'run.spare_limit': DEVICE, 'run.spare_brief': DEVICE, 'git.land_edited': DEVICE, 'run.questionnaires': EVERYONE, 'run.grill': EVERYONE, 'run.web_open': DEVICE}
# shown only while its parent is on
_PARENTS: dict[str, str] = {
    'run.spare_brief': 'run.spare_limit',
    'run.approve_wait': 'run.approve', 'run.approve_batch': 'run.approve', 'run.approve_diff_lines': 'run.approve', 'run.issues_trust': 'run.issues_watch', 'run.issues_reply': 'run.issues_watch',
    'git.pr_max': 'git.pr', 'git.pr_reviewer': 'git.pr', 'git.pr_queue': 'git.pr',
    'run.review_min_lines': 'run.review', 'run.web_port': 'run.web', 'run.web_https': 'run.web', 'run.web_open': 'run.web',
    'run.fix_ahead_max': 'run.fix_merges', 'models.review': 'run.review', 'run.auto_release': 'run.releases',
}
# a choice in words: value -> what its control says
_CHOICES: dict[str, dict[str, str]] = {
    'run.mode': {'rapid': 'Rapid', 'normal': 'Normal', 'careful': 'Careful', 'production': 'Production'},
    'git.land_edited': {'wait': 'Wait', 'wip': 'Set aside'},
    'run.issues_trust': {'skeptical': 'Check first', 'trust': 'Do as written', 'contributors': 'Trust contributors', 'members': 'Trust members'},
    'run.remote': {'auto': 'Auto', 'true': 'On', 'false': 'Off'},
    'run.remote_slots': {'open': 'When I open one', 'always': 'Always'},
    'run.grill': {'ask': 'When I ask', 'big': 'Also big asks', 'off': 'Off'},
    'run.voice_learn': {'ask': 'Offer', 'off': 'Off'},
    'run.needs_order': {'oldest': 'Oldest first', 'newest': 'Newest first', 'plan': "The plan's"},
    'run.spare_limit': {'false': 'Off', 'true': 'Near the weekly reset', 'now': 'Now'},
    'run.spare_brief': {'proposal': 'One proposal', 'deep': 'Deep audit'},
    'run.engine': {'terminal': 'Terminal', 'stream': 'Stream'},
    'run.ci_watch': {'auto': 'On', 'false': 'Off'},
    'run.issues_watch': {'true': 'On', 'false': 'Off'},
    'run.issues_reply': {'auto': 'Post at once', 'ask': 'Ask me first'},
    'run.followups': {'auto': 'Start them', 'ask': 'Hold for me'},
    'run.control_idle': {'1h': '1 hour', '3h': '3 hours', '6h': '6 hours', '8h': '8 hours', '12h': '12 hours', 'false': 'Never'},
    'ui.chat_quiet': {'1h': '1 hour', '3h': '3 hours', '6h': '6 hours', '12h': '12 hours', '1d': '1 day', 'false': 'Off'},
    'models.provider': {'claude': 'Claude Code', 'copilot': 'GitHub Copilot', 'codex': 'Codex', 'gemini': 'Gemini', 'ollama': 'Ollama', 'antigravity': 'Antigravity'},
    'models.control': {'opus': 'opus', 'sonnet': 'sonnet', 'haiku': 'haiku'},
    'models.review': {'opus': 'opus', 'sonnet': 'sonnet', 'haiku': 'haiku'},
}
# F174: a table value set by two controls on its row: each one's label, and a count's choices. F422: with 'on', the switch
# turns the count on at its 'every'
_PARTS: dict[str, dict] = {
    'run.auto_release': {'every': {'label': 'Every', 'counts': [5, 10, 20], 'unit': 'tasks'}, 'idle': {'label': 'When idle'}},
    'run.auto_audit': {'on': {'label': 'On', 'every': 50}, 'every': {'label': 'Every', 'counts': [25, 50, 100], 'unit': 'tasks'}},
}
_UNITS: dict[str, str] = {
    'run.weekly_max': '%', 'run.session_max': '%', 'run.approve_wait': 'min', 'run.slot_max_gb': 'GB',
    'run.min_free_gb': 'GB', 'run.proc_max_gb': 'GB', 'run.min_free_mem_gb': 'GB', 'run.full_every_hours': 'h',
    'run.command_timeout': 's', 'run.hooks_timeout': 's', 'run.idle_timeout': 's', 'run.gate_timeout': 's', 'run.fix_timeout': 's', 'run.stall': 's', 'run.task_usd': '$', 'run.context_warn': 'k tokens', 'plan.context_kb': 'KB',
}

# F448a: a sentence on what a risky change of a 'file' group setting does
_WARNS: dict[str, str] = {
    'run.test': 'Every task and merge uses it at once: one that always fails lands nothing, one that always passes lands anything.',
    'run.done_test': 'Every running task has to pass it from now on: one that always fails lets no task finish.',
    'run.test_since': 'A command that tests too little lets broken work land until the next whole test.',
    'run.retest': 'A command that always passes makes every failed test count as load, so broken work lands.',
    'run.build': 'A command that always fails leaves every conflict for you.',
    'run.docs_check': 'A command that always fails holds back every docs change.',
    'run.before_start': 'While it fails, no task starts.',
    'run.on_exit': 'It runs in the worktree after every session, and what it deletes there is gone.',
    'hooks.idle': 'Finished work waits to land while it runs.',
    'hooks.merge': 'Finished work waits to land while it runs, after every task.',
    'run.slot_clean': 'It runs in worktrees when disk is short, and what it deletes there is gone.',
    'run.command': 'Every session reaches the runner by it: a wrong one lets no task finish.',
    'run.tools': 'A check that always fails keeps the tasks that need the tool waiting.',
    'run.checks': 'A blocked task that waits on a check no longer here goes on waiting.',
    'run.join': 'A command that joins wrongly loses lines, and nobody looks.',
    'plan.brief_extra': 'It runs each time a brief is made: a slow one holds every start.',
    'plan.outline': 'It runs for each long file in a brief: a slow one holds every start.',
    'run.home': 'The next run makes new worktrees there, and the old folder stays on the disk until you delete it.',
    'run.notes': 'A folder without the old logs loses the open questions, approvals and history.',
    'run.links': 'Too wide a pattern shares files between worktrees that each needs its own of.',
    'run.copies': 'A copy that is in a worktree already is never renewed.',
    'run.slot_env': 'A variable that tests need and that goes away here fails them in every slot.',
    'run.pass_env': 'A variable that tests need and that goes away here fails them in every slot.',
    'run.shared_files': 'Tasks that change a file named here run together, and their merges may conflict.',
    'run.joinable': 'Both sides of a conflict are kept and nobody looks, which breaks code and prose.',
    'git.push': 'Off, finished work stays on this machine.',
    'plan.dir': 'Chats use the task list there at once, and the run from its next start.',
    'plan.repo': 'Chats use the task list there at once, and the run from its next start.',
    'plan.journal': 'Notes in the old folder are no longer shown in briefs.',
    'plan.journal_layout': 'Notes named the other way are no longer found.',
    'run.untested': 'A pattern that matches code lets broken work land.',
    'run.docs_files': 'A pattern that matches code lets broken work land.',
    'run.findings': 'A research task may change and land every file that matches.',
    'run.failures': 'A pattern that misses names takes a test that failed from load as a real failure.',
    'run.flaky': 'A pattern that matches too much files an urgent task for each name it finds.',
    'run.not_attempt': 'A pattern that matches too much starts the same task again and again.',
    'run.rules': 'Sessions that start from now on follow that file, and no longer the one before.',
    'run.prompt': 'It replaces all that sessions are told: what it leaves out, they do not know.',
    'run.prompt_extra': 'Every task that starts from now on gets it.',
    'plan.kinds': 'A letter that goes away takes no new tasks.',
    'models.providers': 'No model of a provider that goes away can be picked.',
}


def _of(table: str, key: str) -> tuple[str, str, str]:
    return WORDS.get(f'{table}.{key}', ('work', key, ''))


def group(table: str, key: str) -> str:
    at = f'{table}.{key}'
    return _GROUP_OF.get(at) or (WORDS[at][0] if at in WORDS else 'upkeep')


def hint(table: str, key: str) -> str:
    """F681: the few words on its row; its description when it has none."""
    return HINTS.get(f'{table}.{key}') or desc(table, key)


def name(table: str, key: str) -> str:
    return _of(table, key)[1]


def desc(table: str, key: str) -> str:
    return _of(table, key)[2]


def home(table: str, key: str) -> str:
    """Where a change is saved: DEVICE or EVERYONE."""
    return _HOMES.get(f'{table}.{key}') or _OLD_HOME[_of(table, key)[0]]


def parent(table: str, key: str) -> str:
    """The setting it appears with, as '<table>.<key>' ('' for none)."""
    return _PARENTS.get(f'{table}.{key}', '')


def words(table: str, key: str) -> dict[str, str]:
    """A pick's values (as JSON reads them, a string bare) and what the control says for each; {} when typed."""
    return _CHOICES.get(f'{table}.{key}', {})


def parts(table: str, key: str) -> dict:
    """The controls that set a table value together (`_PARTS`); {} when one control sets it."""
    return _PARTS.get(f'{table}.{key}', {})


def unit(table: str, key: str) -> str:
    return _UNITS.get(f'{table}.{key}', '')


def warn(table: str, key: str) -> str:
    """What a risky change of it does, in a sentence ('' when it risks nothing)."""
    return _WARNS.get(f'{table}.{key}', '')


def order(table: str, key: str) -> int:
    """Its place on the page: its group's place, then its own in the group (F681)."""
    at, gs = f'{table}.{key}', [g[0] for g in GROUPS]
    if at not in WORDS:
        return len(gs) * 1000 + len(WORDS)
    placed = list(_GROUP_OF)
    return gs.index(group(table, key)) * 1000 + (placed.index(at) if at in _GROUP_OF else list(WORDS).index(at))
