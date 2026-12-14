# T140: live check of the block under Needs you after the last retry

- Reused /tmp/t111demo (slots 1, retries 1, sonnet). Filed F11 there: write c.txt, never commit, never run `done`,
  even when told of saved work. Ran this worktree's code on the person's Claude login (slot env vars unset).
- Result (run.log here): session 1 left c.txt, saved on wip/F11, "back in the pool (retry 1 of 1)"; session 2 left it
  again, saved on leftover/F11, then "LEFT FOR A HUMAN — its sessions left work uncommitted 2 times". `run status`
  lists under "t111demo needs you": "Finish F11 from its saved work on leftover/F11? Its sessions ended 2 times
  without committing [Start it again / Drop it]". Check passes.
- Stopped the run (`run stop --force`). F11 stays blocked in the throwaway demo project in /tmp.

**Not verified**: the run page's Needs you view itself (only `run status`, which reads the same snapshot, was read).
