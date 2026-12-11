# T69 + T68: look of Settings (size pickers; passkeys on)

How: `serve_preview.py PORT [off]` serves this worktree's run page on a throwaway repo (tests/_web.fake_repo) with
`passkey.PASSKEYS_ON` set True (or left off), then `run shot` at 390 and 1280, light and dark. `--click
'[data-workjump="access"]'` jumps to Devices and access. Gotcha: watch_usage takes `state.C` at import, so the script
sets `watch_usage.C` after init, or /snapshot fails with 'NoneType' has no attribute 'run'.

## T69: Model for each size (F730)
Found: both selects were squeezed to ~40px showing just "N" (`.setpick{max-width:50%}` of a small label).
Fixed in 112-settings.css: `.setsizes` a column at the right, each label a flex row (label.small from 120-tools.css
won on order, so the rule is `.setsizes label.small`), the select's max-width lifted. shots/sizes-390*.png: "Simple
[Not set]" and "Complex [Not set]" read whole, light and dark.

## T68: Settings with passkeys on (F729b)
shots/access-on.png, access-on-desk-dark.png: Devices and access shows a "Sign-in" section with its card ("Passkeys
work over https only…") before the access card. shots/access-off.png: with passkeys off no Sign-in heading or card;
the access card follows Notifications. Both as F729b meant. No change made.
Seen, not changed (outside this check): the "Who can open the run page" select is cut ("Only this machin") at 390;
with passkeys on that access card stands under the Sign-in heading.

## Not verified
- The passkey card over https (its Add a passkey button): needs the run page at its Tailscale https address and a
  device with a passkey authenticator; run shot has no flag to accept a self-signed certificate here.
- Runner Home's Sign-in devices (061-signin.js) with passkeys on: Runner Home not served in this harness.
