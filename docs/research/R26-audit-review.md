# R26 review of the audit (audit.py, prompt, lenses, budget, fix limit)

Evidence: R25's findings file (docs/research/R25-full-audit.md), audit.py, the audit settings in config.py. No cost log of an auto audit exists yet (`auto_audit` is off by default), so cost claims below are from the caps, not measured.

## What R25 caught, missed, cost
- Caught: modules past the split cap (plan.py 3733 lines), one pair of duplicated wording, the word `ticket` in docs.
- Missed or shallow: it says itself it was a size scan, grep and glossary check, "not a line-by-line read of 62k lines". The four lenses gave 2 to 3 bullets each; the assumption and bad-call lenses found layout facts, not assumptions made in decisions. It also ran with tasks still open, so no `Audited:` range and no pick sheet.
- Cost: not recorded in the file. The cap is 1,000,000 tokens (`audit_tokens`); a whole-repo first audit cannot read 62k lines in that, so "start at what changed last and go back until the cap" ends as a scan.

## Proposed changes
1. Queued: the prompt asks each lens finding for path:line evidence and the check that confirmed it, and drops a finding with none (the R25 bullets "assumed to hold" had no check). Files: agent_runner/audit.py.
2. Queued: a first audit with no earlier `Audited:` line is split by area into several tasks, one per lens or area, each with its own cap, so a whole repo gets read instead of scanned. Files: agent_runner/audit.py.
3. Queued: the audit file records its own spend (tokens used of the cap) in a line, so the next review has a cost to read.

## Argued against
- Raising `audit_tokens`: one session reading more drifts; change 2 is the better lever.
- Turning lenses on by default: they add prompt weight, and R25 gave no proof they find more than the base list; wait for change 1's evidence.
- Changing the fix limit (dead references only): R25 shows no case where it was too tight or too loose.
- R25's "after: all can never be met" (the plan always has open tasks): real, but it is a note about R25's own task, not the audit's code; `queue` already runs when idle.
