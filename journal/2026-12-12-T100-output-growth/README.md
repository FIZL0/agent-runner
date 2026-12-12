# T100: tool output growth as a liveness sign

The check found output growth was not watched: a tool with flat CPU but growing output was called stalled. Added watch.tree_written (process tree wchar from /proc/<pid>/io), counted in stalled() beside CPU; test_stalled_output_growth.

**Not verified**: none (mocked clock; real /proc read checked on own pid).
