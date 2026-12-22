# T151 Triage the Try these by hand list

The list (.runner/outcome/by-hand.json in the main checkout's runner state, not in git) showed 11 checks; it now holds 11 entries of which 8 belong to landed tasks and so are listed (B1144, B1165, T150 are still open and not shown). Backup: .runner/outcome/by-hand.before-T151.json.

- Dropped B1161b's oom-kill check: same as T150's (T150 is the task that runs it).
- Dropped B1167 "on Windows/macOS check leftover ttyds": the runner here is Linux; no such device to hand anyone.
- Merged B1164 (Lab from the https run page on a phone) into F752's phone lab check.
- Merged F807 (Run and Stop in a live terminal popup) into B1144's terminal check.
- Merged B1131 (phone cards, pick list, dropdown) into B1130's iPhone check.
- Tried filing B1165's sa-local-runner look as a runner task: refused, B1165 is still open and holds that check itself.
- No shared tool fits the rest (iphone15 is iFizBox's phone; t490 covers none of these).

**Not verified**: none of the remaining checks were run (phone, mic, passkey, reboot, Google sign-in, sudo).

## Second session
By now B1144, B1165, T150, B1161c had landed and the list showed 13. Further trimmed (backup by-hand.before-T151b.json):
- Merged B1161c (died-run push on phone) into F765's push check.
- Dropped T150's oom-kill of the live run: it would end other agents' sessions; the stand-in passed.
- Dropped the T151 entry left by the first attempt (a vague summary of the others).
Now 10 checks. Note: this task's own `done` must not add a by-hand check, or the list goes to 11.

## Third session
The list had grown to 20 checks. Backup: by-hand.before-T151c.json. Now 10:
- Merged F814 (H, W, 2 keys) into T47's run-app check; B1172 (Lab on agent-lab) into F752; B1165 (sa-local-runner Lab button) into B1144's Tools page check; T159 into T162 (same usage-limit pause look); T179 (plan add over ssh) into F797's host-over-ssh check.
- Dropped T160, T173, T116 (whole live runs with real agent sessions: not a person's check, and the stand-ins passed) and T165, T180 (need a real ssh host: `ssh omarchy-desktop` fails name resolution here; F797's check keeps a host-over-ssh step).
- Tried: ssh omarchy-desktop (could not resolve). No shared tool (t490, iphone15) fits any of the rest.

**Not verified**: none of the 10 remaining checks were run (phone, keyboard, passkey, reboot, Google sign-in, sudo, desk computer, live desktop): they need a person.

## Fourth session
List had 12. Backup: by-hand.before-T151d.json. Dropped T184 (a real tool quiet past 65 min: an hour of paid session, stand-in passed) and T185 (a live reviewer verdict: a runner check, not a person's). Now 10. The wip branch's other files were stale copies of old main and were not brought over.

**Not verified**: the 10 remaining checks need a person (phone, keyboard, passkey, reboot, Google sign-in, sudo, desk computer, live desktop).
