# F783: research tasks land quietly or end on a findings page (issue #16)

- brief.py RESEARCH_PROMPT: rule for how an R task ends (quiet by default; findings page + `--ready`/`--ready-link`
  and `--pri later` fix tasks when a person must pick; `journal/<ID>/findings.html` fallback).
- plan.py: R kind description says the same in short.
- guide_topics.py `concepts` topic: the control session publishes a landed task's unpublished findings.html.
- Tried putting the control rule in the control brief itself: over BRIEF_MAX. Moved it to the guide topic.
- First attempt: test_control failed on main (fixed by B1123). Retry: brought the wip changes onto current main,
  test_brief, test_plan, test_control pass. Review: publish-page now names the file; fallback gives --ready-link to
  the file; dropped the "no K task" line (not asked). Control brief stays under BRIEF_MAX, so the rule stays in the guide.

**Not verified**: no automatic publishing code for findings.html when it lands; the control session does it by
the guide rule (the issue asks for that behaviour, not code). Whether a non-URL --ready-link shows usefully in Needs you.
