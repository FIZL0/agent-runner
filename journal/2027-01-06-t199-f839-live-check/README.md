# T199 Live check of F839 (stale Needs you items)

- agent-runner Needs you still shows T188 (Update to 0.137.0) beside T193 (0.138.0): not yet shed.
- Reason: F839 (merge 18199f4f8) is in no release; `git tag --contains` is empty, latest tag v0.140.3,
  installed agent-runner is 0.140.2. Runner Home runs the installed build, so its sweep has no F839 code yet.
- iFizBox is not checked out on this machine (~/repos/iFizBox missing), so its Needs you can't be read here.
- Blocked with --until version:0.140.4 (the first release that can hold F839).

**Not verified**: the whole check; waits for a release with F839 installed and a Runner Home sweep.
