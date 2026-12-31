# T282: plan ask --host against a real second machine

- Ran `./run plan ask "T282 test: … [Yes / No]" --option Yes C … --host omarchy-desktop --project /tmp/t282-scratch`
  against a scratch git repo made on the real second machine (omarchy-desktop, agent-runner 0.154.2), so no real
  project got a stray card. Exit 0, the remote's output came back, then "(stored on omarchy-desktop, in /tmp/t282-scratch)".
- On the remote, `.runner/option-tasks/<name>.json` held the question and its option task as sent (quoting intact).
- `host_target('veil')` resolves to ('omarchy-desktop', '/home/ryha/repos/veil') from the hosts list; an unknown name gives folder ''.
- Removed /tmp/t282-scratch on the remote afterwards. No code change.

**Not verified**: the card showing in the remote run's Needs you (needs a control turn to end there; the scratch repo
has no running runner). The name-only form (`--host veil`) was not run for real, to keep a test card off a real project.
