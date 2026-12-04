# F619: slow agent-runner start-up and submenus on Windows

Measured on the work laptop over SSH (Host work-laptop, PowerShell 7, uv tool install 0.103.0 -> 0.104.0).

## What was slow
- `agent-runner --version` through uv's `agent-runner.exe`: 1.5 to 11.5 s, random. The same through the
  tool's `Scripts\python.exe -m agent_runner`: 0.5 s. `python.exe -c pass`: 0.2 s. The uv launcher exe is
  NotSigned, python.exe is Valid (signed): the endpoint protection scans each start of the unsigned exe.
  `sa.exe` (another uv tool there) is just as slow, so it is the launcher, not our code. Python import: ~0.1 s.
- The run picker (bare `agent-runner`, and entering the launcher, a "submenu"): device_sessions + picker_rows
  took ~7 s; 63 git processes (~80 ms each), from 20 Config reads (working_branch.pulled, keep_local_ignored).

## What I did
- `agent_runner/ps_launcher.py`: on Windows (installed, not a clone) every command keeps `agent-runner.ps1`
  beside the exe, starting the signed python.exe with `-m agent_runner @args` (piped input passed on, the
  exe as fallback, exit code kept). PowerShell runs a .ps1 before an .exe of the same name in the same
  folder (checked there; execution policy RemoteSigned lets a local script run). Result: 0.47-0.56 s, 4 of 4.
  cmd.exe still takes the .exe (unchanged).
- `config._keep_local_ignored_once`: Config runs the .git/info/exclude check once per clone per process.
- `cmds` picker now gathers its rows and refreshes a picked row through `picker_reads.py` (one
  `git_memo.reads()` scope each; in a module of its own as cmds.py is held under 1500 lines by test_runner).
  Picker rows: ~7 s -> 4.4 s on opening (cold: the first `rev-parse --show-toplevel` per checkout, 47 git
  processes, about 1.2 s of them from the slot worktrees in ~/runs), 1.4-1.5 s for each refresh after.
- Upgrade checked there twice: `agent-runner upgrade` from the exe (0.103.0 -> 0.104.0, worked) and from the
  .ps1 (python.exe from the tool folder running: the tool folder moved aside, fresh install, worked, exit 0).
  The installed files I patched for the test were replaced by that reinstall from main.

## Tried that failed
- Adding `log` to git_memo's reads and normalising its cwd key: no change (each git question was already
  asked once per project), so reverted.
- Driving the interactive picker through `ssh -tt` with keys piped in: PowerShell printed nothing; so the
  picker screen itself was timed through its functions, not by hand.

## Not verified
- The picker screen drawn in a real Windows terminal after the change: no interactive TTY over this SSH;
  its row-gathering functions were timed on the laptop instead.
- `agent-runner.EXE.old` stays in ~/.local/bin while an old agent-runner.exe (pid 27596, the person's own
  run started at 11:05) still runs; it is deleted on a later start, as before (B960).

Next: keep each checkout's top and main checkout between runs (a small file), so the picker's first open skips its ~30 `rev-parse` processes on Windows.
