# F783: research tasks land quietly or end on a findings page (issue #16)

- brief.py RESEARCH_PROMPT: rule for how an R task ends (quiet by default; findings page + `--ready`/`--ready-link`
  and `--pri later` fix tasks when a person must pick; `journal/<ID>/findings.html` fallback).
- plan.py: R kind description says the same in short.
- guide_topics.py `concepts` topic: the control session publishes a landed task's unpublished findings.html.
- Tried putting the control rule in the control brief itself: over BRIEF_MAX. Moved it to the guide topic.
- test_control.py fails on main already (brief 9606 > 9500), unrelated: filed B1123 (critical). (The first attempt's B1116 was never filed; it parked on that gate failure.)
- Second attempt: brought the first attempt's change over from wip/F783 unchanged; test_brief passes.

**Not verified**: no automatic publishing code for findings.html when it lands; the control session does it by
the guide rule (the issue asks for that behaviour, not code). test_control fails on main before this change.
