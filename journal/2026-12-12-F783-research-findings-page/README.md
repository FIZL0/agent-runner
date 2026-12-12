# F783: research tasks land quietly or end on a findings page (issue #16)

- brief.py RESEARCH_PROMPT: rule for how an R task ends (quiet by default; findings page + `--ready`/`--ready-link`
  and `--pri later` fix tasks when a person must pick; `journal/<ID>/findings.html` fallback).
- plan.py: R kind description says the same in short.
- guide_topics.py `concepts` topic: the control session publishes a landed task's unpublished findings.html.
- Tried putting the control rule in the control brief itself: over BRIEF_MAX. Moved it to the guide topic.
- First attempt hit test_control failing on main (B1116/B1123, now fixed). Retry: brought wip over, test_brief,
  test_plan, test_control, test_guide_control pass. Review: fallback now says no `--ready-link`; R kind names the
  parked fix tasks.

**Not verified**: no automatic publishing code for findings.html when it lands; the control session does it by
the guide rule (the issue asks for that behaviour, not code).
