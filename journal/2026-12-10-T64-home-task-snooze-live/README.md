# T64: live check of All projects' + Task and Snooze (F700)

Ran a real Runner Home (`home serve 18764`) with its own config dir
(`AGENT_RUNNER_HOME_CONFIG=/tmp/t64/cfg`) and a scratch project /tmp/t64/proj.

- + Task: POST /act `{"name":"task","arg":"T Check task from Home"}` -> `added T1`; the
  line appeared in the scratch project's plan/TODO.md.
- Snooze: POST /snooze on -> registry `snoozed: {proj: now+86400}`, shown by /projects;
  off -> `{}`; an unknown project -> 404 "no such project".
- Page (headless chromium, 390 dark): a snoozed project (openmx-mods) left the Needs you
  cards, the count dropped by its 1, and it shows under "snoozed until tomorrow" with Wake.
  Clicking + Task opens the form with project picker, kind picker, text, Add/Cancel. No overflow.

No code changed: everything worked.

**Not verified**: the snooze coming back after a real day (only the until-time was checked);
the Add button clicked in the browser (the same /act call was made by curl). The server's
pid from `$!` was already gone at kill time; `timeout 600` ends that Home by itself.
