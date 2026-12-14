# T91: check F751 (Why it waits opens expanded) on a real card

Took headless screenshots (390 px wide) of the live run page (port 43151), which runs main with F751, clicking a real Needs you card:

- `open-card-F543.png`: the passkey-invite CONFIRM card. On the first press, "Why it waits" is open (chevron down, its text "Resolve by hand." shows) and "Full task" stays folded. Pass.
- `open-card-F658-no-why.png`: a control-session question that has no blocked note, so no Why it waits section is shown. That is expected (askWhyFold draws nothing without text).

Tried first: the first card (the check list), which has no task, so it has no Why section; F567 and F654 were not on the page.

No code change was needed.

**Not verified**: a real phone (only the headless 390 px browser was used).
