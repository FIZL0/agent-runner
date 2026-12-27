# T248

The test forced mtime with utime but ctime (unsettable) moved when a rewrite crossed a second under load, so git status saw the file dirty. Set core.trustctime=false and core.checkStat=minimal in the test repo.

**Not verified**: a reproduction under real load (race is timing-dependent); passes here.
