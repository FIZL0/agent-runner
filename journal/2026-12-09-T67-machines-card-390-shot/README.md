# T67: 390px screenshot of the Machines card with an SSH device

Built a static page with all of `agent_runner/page/*.css` joined and the exact markup `machinesHTML` in
130-tools.js draws (this machine, ryha as `ssh omarchy-desktop`, and a long user@host -p port), then ran
`run shot --width 390`, light and dark. Overflow: none in both; the long ssh host wraps inside the card
(`.tooltext` overflow-wrap:anywhere), text readable in dark mode. No code change needed.

**Not verified**: the card inside the live run app with a real SSH device saved (the markup was copied
from machinesHTML by hand, not rendered by the page's JS); the CSS is the real page CSS.
