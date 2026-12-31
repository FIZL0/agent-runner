# T299: test_build_clean robust

Race: test_sweep aged only the file inside the old incremental session `s-old`, not the folder. `_mtime` takes the
folder's own mtime too, so both sessions' newest time was "now"; with coarse fs timestamps under load they tie and
`max` keeps whichever `_kids` lists first, so the old session could be the one kept. Fix: age `s-old` whole
(folder and file) one day back after `s-new` is written.

Passed 3 times in a row (with TMPDIR on /home: /tmp on this machine is out of inodes, 258 free, which made every
fixture fail with "No space left on device"; not caused by this suite, not changed).

**Not verified**: the original gate log was not available, so the failing check is inferred from the code, not seen.
