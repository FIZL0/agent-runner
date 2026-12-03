# Windows paths audit (R28, goal G1)

Method: read-only grep of `agent_runner/` (no Windows machine to run on). Findings, each with a queued fix.

## 1. Long paths over 260
Worktrees sit under the runner home, then `<slot>/<repo>/...`; a deep repo path plus build folders passes 260.
`git worktree add/remove` and `shutil.rmtree` (asks.py, build_clean.py) fail on such paths unless `core.longpaths=true` and the OS long-path setting are on. Nothing sets or checks either. Fix: set `core.longpaths` on worktree creation, warn in setup check when the worktree path is long, and use a `\\?\` prefix for rmtree.

## 2. CRLF and autocrlf
No `.gitattributes` in the repo. With `core.autocrlf=true` plan/TODO.md is checked out as CRLF. Python `read_text()` without `newline` translates reads, but `write_text()` on Windows writes `\n` as `\r\n`, so plan_guard.py:48, plansync.py:243-247 and plan_merge.py:254,275 write CRLF into a file git then sees as changed; `plan_merge` splits on `\n` and the `merge=union` attribute (plansync.py:76) merges line by line, so stray `\r` makes false conflicts and tick regexes ending in `$` can miss. Many readers use `splitlines()` (safe); the writers are the risk. Fix: add `.gitattributes` (`plan/** text eol=lf`), and write plan files with `newline='\n'` through one helper.

## 3. Backslashes in worktree links
Links to a worktree or file built from `str(Path)` give `C:\...\x` in page and ask text, which is not a valid URL and breaks markdown. Fix: use `Path.as_posix()` / `as_uri()` when a path goes into a link or the page; also git arguments such as `git show rev:path` (audit_fix.py:236 via `_rel`) must use `/`.

## 4. File locks on open logs block worktree removal
Windows refuses to delete a directory holding a file open by a live process. cancel.py:182 and cmds.py:127,162 run `git worktree remove --force` and report failure after a single try; session logs (stdout/stderr handles, control.py:1301) stay open while the child runs. POSIX-only code (fcntl, killpg, `/tmp`) is guarded with plat.WINDOWS in places but not all (device_page.py:149-165, attach.py).
Fix: stop the process and close its log handles before removal; retry removal a few times with a short wait; on failure leave the worktree and queue a cleanup at next start instead of failing the cancel.

## Queued
See the tasks filed from this audit (plan list, "Windows").
