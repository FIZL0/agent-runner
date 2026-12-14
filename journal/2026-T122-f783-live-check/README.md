# T122: live check of the F783 research rule

Looked at main's log: the last R tasks (R29, R30, R31) all landed before F783,
so no research task has run under the rule yet. T121 already decided to drop the
retry chain: the next R task that lands is the live check. No code changed and no
new retry is filed.

**Not verified**: the live R-task behaviour; no R task has landed since F783.
