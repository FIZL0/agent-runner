# T44 test_web_home drivers drain stdout before exit

F669 already fixed the need popup and two other drivers. The pull refresh driver (test_pull_refresh_f401) still ran `console.log(...);process.exit(0)`. It now writes, then exits in the write's callback. First try failed: `'\n'` inside the Python string became a real newline in the JS. Escaped it as `'\\n'`. test_web_home passes.

**Not verified**: the cut under load was not reproduced here; the fix follows the same pattern F669 used.
