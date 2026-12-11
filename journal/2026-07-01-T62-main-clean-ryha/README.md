# T62: real main clean-up on opentennis on ryha

- ryha = `ssh omarchy-desktop` (user ryha). Ran the "auto" command by hand in ~/repos/opentennis:
  `python3 tools/context_prune.py --delete && python3 tools/context_prune.py --empty`.
- Free disk 724.28 GB -> 729.63 GB (+5.3 GB); context/ 48G -> 43G.
- Finding: `--delete` moved its files, then crashed in the empty-dir sweep with
  PermissionError on root-owned empty dir context/m157/perf/debs/partial (exit non-zero).
  Under `&&` the run's clean-up would log "failed" every day and skip `--empty`. Fix belongs in
  opentennis tools/context_prune.py (catch OSError around os.rmdir); `plan add` from this slot
  refuses another project, so it is handed on as --next.

**Not verified**: the run's own daily tick on ryha (only the command it runs was run by hand; the
merge-lock guard was not held, no merge was running on ryha's opentennis at the time is assumed).
