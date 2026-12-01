# R25 full audit (measured, light pass)

Measured: 197 modules, ~64k lines; largest: plan.py 3508, home.py 1911, vitals.py 1604, devices.py 1517, merge.py/slots.py/control.py 1500 each. 276 test files. 178 `except Exception` sites. 37 TODO/FIXME marks. 7 `shell=True` sites (all run configured commands from runner.toml / task text).

## Assumptions
- Configured commands (checks, exit hooks, shared tools) are trusted shell strings; a task text or runner.toml from an untrusted source would run arbitrary commands. Fine for a single-owner machine; should be written in docs/SETUP.md.
- plat.py quotes for sh and cmd.exe; Windows paths are less tested than POSIX.

## Bad calls
- plan.py at 3.5k lines is the file every task touches, so tasks wait for each other. Splitting it by area is the main structural debt.
- Several modules sit at exactly 1500 lines, which suggests a line cap met by splitting rather than by design; check that splits follow areas.

## Clashing features
- Not a full audit: no clash was reproduced. Candidates to test: `wait-for` vs `--after` vs `--until` (three waiting mechanisms), and control sessions vs `take` (two ways to start work now).

## Slop
- 178 broad `except Exception` handlers can hide failures; sample them and log or narrow those that swallow silently.
- 37 TODO/FIXME marks to triage.

## Needs an answer
None that block work; the follow-ups are filed as plan tasks.

## C74 triage (measured)
- TODO/FIXME: in `agent_runner/` only 4 lines match, and all 4 are mentions of the file `TODO.md`, not marks. No real TODO/FIXME debt; the earlier 37 counted those mentions.
- `except Exception`: 178 sites; 26 swallow silently (body is only `pass` or `continue`). The rest log, record or return a value. The silent ones are best-effort cleanups and probes; narrowing or logging them is left as a per-module job when that module is next touched, not a bulk edit.
