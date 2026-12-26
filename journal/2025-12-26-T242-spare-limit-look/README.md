# T242: page look of F843's Use spare limit card

Ran a Home server from this worktree (`home.serve_home` on 127.0.0.1, a spare port, the real registry) and took
headless shots with `run shot --wait '[data-k="spare"]'`: 390px light, 1280px dark.

- 390px: the card sits under "Start when this device starts": intro line, "Every project" with its select on one row,
  then one small row per project with its setting. No sideways overflow.
- 1280px dark: same card, select stretches the row, readable contrast, no overflow.

At first I thought the select squeezed the "Every project" label, and I added a CSS rule. A second shot showed the
label was already on one line, so I took the rule back out. Nothing in the code changed.

**Not verified**: changing the select in the browser. Picking a value writes the real device file
(~/.config/agent-runner/runner.toml) on this machine, and the save is already covered by F843's tests. I did not
see a project with its own setting ("· its own setting"), because no project here has one.
