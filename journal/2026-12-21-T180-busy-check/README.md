# T180: ssh busy check on a real host

- No ssh host reachable here (omarchy-desktop, t490 via omarchy-tp: name resolution fails; ssh localhost: no key).
- Ran `_busy`'s remote command through bash against the real agent-runner checkout instead: it crashed
  (`Config("<str>")` -> TypeError), so every remote look counted as busy and was never dropped.
- Fixed: wrap the path in `Path(...)`. Verified: T179 (in slot s1) -> busy, C1 -> not busy.
- Added test `busy_remote` running the command through bash on this checkout.

**Not verified**: the real ssh hop to another machine (no host resolvable from here).
