# B1147a Outcome cards an agent can act on are queued again, or closed after 2 tries

Reproduced: copied iFizBox's five outcome files (ssh omarchy-desktop, ~/repos/iFizBox/.runner/outcome/{T170,T168,F587,T165,B648}.json)
into tests/fixtures/ifizbox_outcomes and wrote tests/test_outcome_act.py, which replays them through `outcome.asks`.

Before the fix (main's code), the check failed:
  FAIL none of the iFizBox cases stays under Needs you
         got ['outcome-B648', 'outcome-F587', 'outcome-T165', 'outcome-T168', 'outcome-T170']
Cause: all five were already `settled` (F735), and settled outcomes were never looked at again; their next try had
not been queued (plan add refused or failed in iFizBox; the plan repo is private, so I could not see why), so they
stayed as Fix it cards.

Fix (outcome_triage.act, run once per outcome even when already settled, marked `acted`):
- a login, unplugged/missing hardware, taste or real-world words: the card stays;
- first try whose words name something an agent can do (Simulator, iPhone, WebDriverAgent, re-sign, serve, a [run.tools] entry): queued again (`--after` the task); if plan add refuses, the card stays;
- the 2nd try or later in a chain (counted from the task ids its title names): closed, history note "closed after N tries: ...".
After: tests/test_outcome_act.py all checks passed; B648 queued as a T task, the other four closed with a note; a login case stays.

**Not verified**: the real iFizBox run picking it up (it needs this change landed and that runner upgraded); why iFizBox's plan add refused the next tries (private plan repo, no access).
