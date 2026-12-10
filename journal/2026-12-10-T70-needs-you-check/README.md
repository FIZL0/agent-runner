# T70: the live Needs you list after F735

Ran `run needs` against the live run (agent-runner's own, on the build with F735) and took a
headless shot of the run page.

Found: 7 items. Only one outcome card (`outcome-F696`, "Left behind: main checkout has two
unpushed commits"), a real leftover a person must clear. The by-hand bundle reads
"10 checks to try by hand"; the other outcome files kept (T47, T53, T55, T60, T64, T65, B1076)
are settled and not listed. Before F735 there were ~27 such items. So F735 holds on the live list.

Seen in passing: a few bundle steps are still terse ("macOS setpriority and Windows paths",
"Antigravity CLI on ryha"); they are real device checks, written by the tasks' agents.

**Not verified**: the vimcord project's list on ryha (another machine's run; this check was the
agent-runner run here).
