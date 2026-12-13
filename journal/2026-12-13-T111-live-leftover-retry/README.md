# T111: live check of F780 (retry a task whose session left work uncommitted)

- Made the example project (`run demo /tmp/t111demo`), set `[run] slots = 1`, `retries = 1`, sessions on sonnet,
  and one task F9 whose text tells the first session to write note.txt and end without committing, and a session
  told of an earlier attempt to bring the file over and finish with `done`.
- Started the run from this worktree's code on the person's Claude login (normal subscription, no API key).
- Result (run.log, copied here): first session exited; "saved on wip/F9"; "its session left work on wip/F9; back in
  the pool (retry 1 of 1), the next session starts from there"; a second session started a minute later, its brief
  said "An earlier attempt that did not land is on wip/F9", it brought note.txt over, ran done; F9 landed and ticked.
  The retry happens and the log shows it: check passes.
- Stopped the run. `run demo --remove` then refused ("a session (page) is up") although no run was up: filed B1133.

**Not verified**: the leftover/<ID> path (a session with commits plus uncommitted files) and F780's own
brief_line wording: this live case had no commits, so it was saved on wip/F9 and the older wip brief line was used.
The "after the last retry, blocked under Needs you" path was not reached live (the retry succeeded); weekly usage was
at 97%, so I did not spend more sessions on it.
