# B1359: idle CPU of the iFizBox run (still broken after B1352)

## What I did
- The iFizBox run on omarchy-desktop is **stopped** now (`.runner/run.pid` says `stopping: true`, pid 2958480 gone),
  so the run itself could not be sampled. py-spy is not installed there.
- Built a copy instead, on omarchy-desktop: `~/b1359/ifiz` (git clone --local of iFizBox, origin removed) with a
  full copy of its `.runner` (2.6 GB, 2799 files), its runner.local.toml (auto_upgrade off), the copy's control*.pid,
  run.pid, web-push.json and run-page-copy.* removed (the pids named live real claude processes), a `claude` stub on
  PATH (sleeps), this branch's code in `~/b1359/ar`, and later a copy of the 1.2 GB of transcripts
  (`~/.claude/projects/-home-ryha-b1359-ifiz`) so the copy sees the same chat history the real run sees.
- Measured utime+stime (and children) from /proc/PID/stat, per minute:

| setup | CPU, % of one core |
|---|---|
| main code, `run 0`, 10 min | ~2.0% (100-130 ticks/min) |
| 0.161.0 (the reported version) as Runner Home restarted it, paused, 5 min, before and after the transcripts copy | ~1.8% |
| main code, `run 2`, weekly cap hit (no slot busy, not paused), 5 min | ~2.3% (+~1% in git children) |
| same, with 3 stand-in live chat processes (pid files as the real run had) | ~2.3% (+~1%) |

- 60 SIGUSR1 stack dumps (F909), one a second: every thread sat in a sleep/wait (update_watch, memory_watch,
  stop_now.watch, the servers); a few subprocess waits and a plansync lock. No hot spot.
- Most of the copy's CPU is in short-lived threads (living threads' own ticks add up to far less than the process's).

## Result
Could not reproduce: no setup I could build shows anything near 38%; all stay under the 5% the check asks.
So I changed no code (a guessed fix is not the bug fixed). Blocked for the person to start the real iFizBox run again,
so the next session can sample that run itself (SIGUSR1 dumps, per-minute /proc/stat).

## Accident, recorded
Starting a run in the copy listed it in Runner Home, and Home restarted it twice as `run --force` with the real
claude (0.161.0). The copied PAUSE file held it paused, so nothing started; I stopped it with `run stop` and
unlisted it from Home (`home.remove_project`). Next time: start a copy with a PAUSE file or stop it with `run stop`,
never by a kill, or Home restarts it.

## Left behind on omarchy-desktop (not deleted: the rules allow deletes only inside my worktree)
`~/b1359/` (the copy and code, ~3.4 GB), `~/runs/ifiz/` (its slot spares), `~/.claude/projects/-home-ryha-b1359-ifiz`
(1.2 GB transcripts copy), and `/home/ryha/b1359/ifiz` in home.json's hidden list.

## Not verified
- The real iFizBox run's idle CPU: it is stopped; needs the person to start it.
- Whether the 38% came from something only the real run has (its 32 worktrees of a 12 GB checkout, live slot
  worktrees with task branches, a page open elsewhere, or a 30 s window that caught a periodic job).
