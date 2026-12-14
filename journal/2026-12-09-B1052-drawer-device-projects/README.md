# B1052 drawer follows the picked device

- Reproduced: new test `test_drawer_follows_device_b1052` (tests/test_web_home_allprojects.py) failed on the base:
  with device p1 open, the drawer listed Alpha (this machine's) and the footer said omarchy-desktop; no /dev/p1/projects read.
- Fix: 052-device.js `devSide()` reads the open device's projects through Home's `/dev/ID/projects` (the peer proxy
  forwards to that Home's /projects); 050-home.js `allSide()` lists them and names the device in the footer.
  Same test passes after.
- Decision: another device's rows are plain rows, not links: this page has no address/token for that device's app.

**Not verified**: a real second Home over Tailscale (only one machine here); the headless screenshot at 390 px was not taken,
the drawer state needs a peer Home to answer, covered by the node driver instead.
