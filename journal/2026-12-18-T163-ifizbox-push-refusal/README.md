# T163: the check B1179 skipped (iFizBox push refusal on the ryha desktop)

Split: not needed. The "34 code files" came from the brief's text being parsed as files; the
task is one check with no code change, so I narrowed it with `plan edit` to the journal only.

## Reaching the desktop
`omarchy-desktop` has no HostName in ~/.ssh/config and does not resolve by DNS, but
`tailscale status` lists it at 100.90.204.78. `ssh -i ~/.ssh/id_ed25519_desktop ryha@100.90.204.78`
works (host key accepted on first use). The `hosts` entry could get that address in a follow-up.

## What the log says (~/repos/iFizBox/.runner/run.log)
- 2026-12-18 01:17 B670, 07:45 B672, 07:48 B671, 07:56 F595: "! main did not push: origin/main
  has moved (or refused it) ... the next merge takes it in before its gate, then pushes."
  Each time the log has only that old wording (the runner there is from before B1179), with no git stderr,
  so the exact refusal text was never written down and can't be recovered now.
- 09:14–09:16 V59 sessions: "origin/main equals v1.5.0, newer commits only on local main" and
  "main diverged from origin". So origin really had moved (the 1.5.0 release commits), and
  the push was a non-fast-forward refusal, not a hook or auth refusal.
- 09:18 B674's session merged origin/main into its branch by hand; 09:26 "B674: pushed main -> origin",
  and every kept task/* branch was dropped. Now main and origin/main are 0/0 apart.

Finding: the reason was origin moving (release pushed straight to origin/main), and the
promised take-in at the next merge did not happen for three merges in a row; a session's hand merge fixed it.
That is the case B1179 covers; nothing new to file.

**Not verified**: the git stderr of those refused pushes. It was not logged and the state is long fixed.
