# T135: live run-page checks left from the by-hand list

Live run page http://127.0.0.1:33177, `run shot` at 390 and 1280.

- Tools (F759): every shot shows "Could not reach the run page to read the tools", though `curl /tools` answers 200 in ~20 ms. The unused-device look could not be seen. Filed B1152. `--wait`/`--click [data-tool="load"]` found no Try again button in 20 s. No overflow.
- Review dark (F733d): 390 and 1280 dark render fine, no overflow; but the Review list was empty ("No change waits for your approval"), so a review card in dark was not seen.
- Talk/fresh chat input (B1105): Talk view at 390/1280 shows a clean input area, no raw escape; no overflow. A brand-new chat was not opened (would create a real chat in the person's run).
- publish-page (B1060/T103): published an HTML with a local `<img>`; the local copy had it inlined as a data: URI. claude.ai upload: "no claude.ai page without Claude Code" on this runner. Removed the test concept copy afterwards.
- Lab frame via Runner Home after restart (B1095): not done; restarting the live run page would cut the other slots' sessions.

**Not verified**
- F759 unused-device look (page fails to load tools headless, B1152).
- F733d with a review card present (none waiting).
- B1105 in a freshly made chat (not creating chats in the live run).
- B1095 (needs a run page restart; would disturb running tasks).
- B1060 upload to claude.ai (no Claude Code on this runner).
