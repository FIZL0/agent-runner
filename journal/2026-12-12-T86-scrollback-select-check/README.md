# T86: run the skipped scrolled-back drag + Ctrl+C check (B1057 via T47)

Read the code: pastMay() (page/092-history.js:13) needs `!FD.whole`; sessions on this machine show whole (harness
view), so the history overlay, and with it B1057's page-side pick, never stands in. T47 already tried 6 live sessions
by CDP and none had scroll-back. Nothing new on this machine changes that, so the check still cannot run here.
In harness view both ends select the same way (the terminal's own selection), so the B1057 mismatch does not arise there.

**Not verified**
- Drag and Ctrl+C scrolled back into history in a live session: needs a session not shown whole (pastMay true) with
  scroll-back; none exists on this machine (harness view everywhere). A person with such a session can try it.
