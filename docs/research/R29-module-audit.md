# R29: module audit (221 files in agent_runner/)

Findings only. Same-name pairs are mostly NOT duplicates (checked by each file's docstring); merge only where jobs overlap.

## Under 60 lines (29 files)
box_font 13, web_actions 18, wt_remove 19, gated_moves 22, https_offer 23, control_speed 24, picker_reads 24, stranded 24, loop_sweep 31, inbox_lock 32, picker_known 33, state_file 33, concept_pick 34, pick_links 34, pr_queue 36, web_upload 37, release_ahead 40, strays 40, agent_hold 46, stop_where 46, ui_model_sheet 46, web_scheduled 47, control_unused 48, plan_question 53, loop_after 54, git_memo 55, ps_launcher 57, home_screen 58, no_push 59.

## Named pairs: verdicts
- web_actions (18, F460a: Settings "share the plan" action) vs web_acts (109, ActsOnce + Talk words, run inside web's namespace): different jobs, confusing names. Rename web_actions -> web_share_plan (or fold into web_scheduled/web_upload family); no merge with web_acts.
- passkey (239, run page sign-in) vs passkeys (443, Runner Home invites + passkeys): different servers. Rename passkey -> page_passkey, passkeys -> home_passkeys. No merge.
- page_copy (claude.ai copy of the run page) vs page_only (page-only process): unrelated. Rename page_copy -> claude_page_copy, page_only -> page_only_proc is optional; low value. Leave.
- control_speed (24, nudge) , control_unused (48, close unused chat), control_reopen (152), control_held (651), control_settled (603): five separate jobs; control_misc already absorbed four (C69). Merge only the two tiny ones: control_speed + control_unused -> control_misc (260 -> ~330). Leave reopen/held/settled (big, distinct).
- picker_reads (24) + picker_known (33): both only used by cmds.py -> merge into one `picker.py` (or into existing picker module if present).
- pick_links (34) / concept_pick (34): pick_links used by cli, web_pick; concept_pick by 5 modules. Merge concept_pick into pick_links? Different jobs; leave unless web_pick is reworked.
- stranded (24) used by sched, slots; strays (40) by merge, pr, audit_fix: unrelated. Leave.

## Proposed C tasks
1. C: merge control_speed.py and control_unused.py into control_misc.py; fix imports/tests. files: agent_runner/control_speed.py, control_unused.py, control_misc.py, cmds.py, ui_model_controls.py, tests/test_control*.py
2. C: merge picker_reads.py + picker_known.py into one picker module. files: agent_runner/picker_reads.py, picker_known.py, cmds.py, matching tests
3. C: rename web_actions -> web_share_plan; passkey -> page_passkey; passkeys -> home_passkeys (update imports, docs/REFERENCE.md names, tests). files: those modules, importers, tests
4. C (low): fold loop_sweep (31) and loop_after (54) into one loop module if they share callers; check first.
Merging tiny files only saves file count; keep each merge no-behaviour-change (as C69 did).
