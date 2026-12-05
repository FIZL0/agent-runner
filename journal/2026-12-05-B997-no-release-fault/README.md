# B997: no release after V60

V60's commit (8475762d) says "No release: nothing user-facing since 0.104.1" (result: not possible). The release workflow run 47471876780 for it completed with success; no failure log exists. No release was expected, so there is nothing to fix. Same as B996.

reproduced: no

Next: have the runner not file a release-fault B task when the V task ends with result: not possible / "No release".

**Not verified**: none
