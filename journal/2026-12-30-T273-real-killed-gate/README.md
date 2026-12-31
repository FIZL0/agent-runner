# T273: run B1304b's skipped check (a real killed gate)

- Ran the real gate loop shape (bash, `timeout 900 python3 ... || { echo FAILED ...; }`) with a python
  process that SIGKILLs itself, the same signal the kernel OOM killer sends.
- Found: bash reports it as `bash: line 1: PID Killed   cmd`, which merge_retry.KILLED did NOT match,
  so a real OOM-killed gate would have got a repair session. Added that form to the pattern.
- test_merge now runs that real loop and checks its real output is seen as killed.

**Not verified**: a true kernel OOM kill on a live run (would mean exhausting this shared machine's
memory beside other slots); SIGKILL is the same signal and output, so the text is the same.
