# T121: drop the retry chain of the F783 live check

The brief says to drop these retries: the check (a live research task following
the F783 rule) can only be seen when a real R task lands, so the next R task that
lands is the live check. No code changed; this task closes the retry chain
(F783 -> T117 -> T119 -> T121) without filing another retry.

**Not verified**: the live R-task behaviour itself; it is seen on the next R task that lands.
