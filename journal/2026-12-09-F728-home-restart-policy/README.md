# F728 Home restart policy per project

Did (per the brief's change of design): each project gets a Docker-style restart policy on this device,
kept in home.json as `restart: {path: policy}` (default unless-stopped, not stored). New module
`agent_runner/home_boot.py`: as `home serve` comes up, a thread starts (Home's `start` action) every project
whose policy is `always`, or `unless-stopped` with its events.jsonl ending in anything but `run stopped` (a run
the machine took down never logs that; a stop by a person does). `no` never starts. POST /restart-policy saves
one; /projects carries `restart` per key. Page: a folded "Start when this device starts" section at the bottom of
All projects, a select per project (If it was up / Always / Never).

Checked: tests/test_home_boot.py; a throwaway Home on port 18728 with its own config dir: /projects gives the
policy, POST saves it to home.json and refuses an unknown one; screenshot at 390px, no overflow.

Decision: the setting lives on All projects (folded section), not a separate Tools page; the brief's file list
names only 050-home.js. A Home that restarts itself on a new version also runs the boot pass (runs already up
are skipped), like Docker's daemon restart.

**Not verified**
- A real reboot / Home restart starting a downed run and resuming its tasks: it would start real runs on this
  machine beside the person's own; the resume is the runner's existing start behaviour, not new code.
- The opened fold's look (screenshot taken only folded; opening needs a click the shot tool does not do).
