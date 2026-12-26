# T244: run B1240's check against comeover

- comeover (ssh omarchy-desktop, /home/ryha/repos/comeover): `gh release list` there fails with
  "GraphQL: Could not resolve to a Repository with the name 'RyanAHayden/comeover'", which matches
  outcome_release._NO_REPO, so gh_release returns 'none' and check_releases files no Fix the release task.
- comeover's B20 waits (check:runner_release_check) for the installed agent-runner to list release_check,
  then sets it to check its AltStore source; that is the path B1240 built.
- No code changed.

**Not verified**: a real V task landing in comeover with B1240 installed there: comeover's installed
agent-runner (0.142.3) does not have B1240 yet, and no V task is queued there now.
